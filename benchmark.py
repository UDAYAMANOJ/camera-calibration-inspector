"""Synthetic flat-ground camera pose recovery, v0.3. Python standard library only.

Conventions match ground-plane.html: x-forward, y-left, z-up; angles in radians
internally; R=Rz(yaw) Ry(-pitch) Rx(roll). Rays are unitless directions, not pixels.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import sin, cos, sqrt, radians, degrees, isfinite
import argparse
import csv
import json
from pathlib import Path
from random import Random
from statistics import median

NOMINAL = (0.0, 0.0, 0.0, 1.0)
TRUE = (radians(1.2), radians(-1.0), radians(2.0), 0.94)
TRAIN = [(float(x), float(y)) for x in (1,2,3,4,5) for y in (-1,0,1)]
HOLDOUT = [(x, y) for x in (1.5,2.5,3.5,4.5,5.5) for y in (-0.7,0.2,0.8)]
DELTA = 0.025  # Huber loss threshold in metres (illustrative, not a release gate)


def rotate(d, pose):
    x,y,z = d
    r,p,w,_ = pose
    c,s=cos(r),sin(r); y,z=c*y-s*z,s*y+c*z
    c,s=cos(-p),sin(-p); x,z=c*x+s*z,-s*x+c*z
    c,s=cos(w),sin(w); x,y=c*x-s*y,s*x+c*y
    return x,y,z


def inverse_rotate(d, pose):
    x,y,z=d
    r,p,w,_=pose
    c,s=cos(-w),sin(-w); x,y=c*x-s*y,s*x+c*y
    c,s=cos(p),sin(p); x,z=c*x+s*z,-s*x+c*z
    c,s=cos(-r),sin(-r); y,z=c*y-s*z,s*y+c*z
    return x,y,z


def unit(d):
    n=sqrt(sum(v*v for v in d))
    if n < 1e-14: raise ValueError("zero-length ray")
    return tuple(v/n for v in d)


def intersect(ray, pose):
    if pose[3] <= 0 or not all(isfinite(v) for v in (*ray,*pose)):
        return None
    x,y,z=rotate(ray,pose)
    if z >= -1e-9: return None
    return -pose[3]*x/z,-pose[3]*y/z


@dataclass(frozen=True)
class Observation:
    ground: tuple
    ray: tuple


def make_observations(points, pose=TRUE, seed=1, noise=0.0, outliers=0):
    """Known independent landmarks; noise perturbs unit rays, not pixels."""
    if outliers < 0 or outliers > len(points) or noise < 0:
        raise ValueError("invalid noise/outlier count")
    rng=Random(seed)
    bad=set(rng.sample(range(len(points)),outliers))
    obs=[]
    for i, (x,y) in enumerate(points):
        d=unit(inverse_rotate((x,y,-pose[3]),pose))
        d=[v+rng.gauss(0, noise) for v in d]
        if i in bad:
            # deterministic large angular corruption, standing in for bad matching.
            d[1]+=rng.choice((-0.13,0.13))
            d[2]+=rng.choice((-0.045,0.045))
        obs.append(Observation((x,y),unit(d)))
    return obs


def residuals(observations, pose):
    out=[]
    for ob in observations:
        q=intersect(ob.ray,pose)
        if q is None: return None
        out.extend((q[0]-ob.ground[0],q[1]-ob.ground[1]))
    return out


def jacobian(observations,pose,h=1e-6):
    cols=[]
    for i in range(4):
        a,b=list(pose),list(pose)
        a[i]+=h; b[i]-=h
        ra,rb=residuals(observations,a),residuals(observations,b)
        if ra is None or rb is None: return None
        cols.append([(x-y)/(2*h) for x,y in zip(ra,rb)])
    return list(map(list,zip(*cols)))


def rank(matrix, tol=1e-7):
    """Numerical rank by elimination; local identifiability only."""
    a=[row[:] for row in matrix]
    if not a: return 0
    pivot=0; scale=max(abs(x) for row in a for x in row)
    for col in range(len(a[0])):
        if pivot >= len(a): break
        p=max(range(pivot,len(a)),key=lambda r:abs(a[r][col]))
        if abs(a[p][col]) <= tol*scale: continue
        a[pivot],a[p]=a[p],a[pivot]
        for r in range(pivot+1,len(a)):
            q=a[r][col]/a[pivot][col]
            for c in range(col,len(a[0])): a[r][c]-=q*a[pivot][c]
        pivot+=1
    return pivot


def solve(a,b):
    """Small linear system with partial pivoting, without NumPy dependency."""
    n=len(b); a=[list(row)+[v] for row,v in zip(a,b)]
    for i in range(n):
        j=max(range(i,n),key=lambda k:abs(a[k][i]))
        if abs(a[j][i]) < 1e-14: raise ValueError("singular system")
        a[i],a[j]=a[j],a[i]
        x=a[i][i]; a[i]=[v/x for v in a[i]]
        for j in range(n):
            if j==i: continue
            x=a[j][i]; a[j]=[v-x*w for v,w in zip(a[j],a[i])]
    return [row[-1] for row in a]


def norms(r): return [sqrt(r[k]**2+r[k+1]**2) for k in range(0,len(r),2)]


def loss(r, method):
    e=norms(r)
    return sum(0.5*x*x if method=="ols" or x<=DELTA else DELTA*(x-.5*DELTA) for x in e)


def fit(observations, method="huber", initial=NOMINAL, iterations=60):
    """Damped Gauss–Newton, Huber IRLS on each landmark's vector residual.
    Returns pose and convergence status. Explicitly rejects rank deficiency
    and invalid intersections instead of reporting a misleading low RMS.
    """
    if method not in ("ols","huber"): raise ValueError("unknown method")
    if not observations: raise ValueError("empty observations")
    pose=tuple(initial)
    r=residuals(observations,pose)
    j=jacobian(observations,pose)
    if r is None or j is None: raise ValueError("invalid initial intersections")
    if rank(j)<4: raise ValueError("insufficient independent geometry (rank < 4)")
    for k in range(iterations):
        r=residuals(observations,pose)
        j=jacobian(observations,pose)
        if r is None or j is None: raise ValueError("invalid geometry during fit")
        w=[1.0 if method=="ols" else min(1.0,DELTA/max(e,1e-15)) for e in norms(r)]
        weights=[t for x in w for t in (x,x)]
        a=[[sum(wt*row[i]*row[l] for wt,row in zip(weights,j)) for l in range(4)] for i in range(4)]
        b=[-sum(wt*row[i]*e for wt,row,e in zip(weights,j,r)) for i in range(4)]
        for i in range(4): a[i][i]+=1e-8
        step=solve(a,b)
        if max(abs(x) for x in step)<1e-9: return pose, True, k+1
        old=loss(r,method); scale=1.0
        while scale>=1/1024:
            q=tuple(v+scale*d for v,d in zip(pose,step))
            rv=residuals(observations,q)
            if rv is not None and loss(rv,method)<old:
                pose=q
                break
            scale/=2
        else:
            return pose, False, k+1
    return pose,False,iterations


def scores(observations,pose):
    r=residuals(observations,pose)
    if r is None: raise ValueError("cannot evaluate every landmark")
    e=norms(r)
    return {"rms_cm":100*sqrt(sum(v*v for v in e)/len(e)),
            "median_cm":100*median(e),"max_cm":100*max(e),"valid":len(e)}


def pose_error(pose,truth=TRUE):
    return {"angle_rms_deg":sqrt(sum(degrees(a-b)**2 for a,b in zip(pose[:3],truth[:3]))/3),
            "height_error_cm":100*abs(pose[3]-truth[3])}


def run(seeds=40):
    results=[]
    hold=make_observations(HOLDOUT)
    for label,noise,outlier_count in [("clean",0.0,0),("noise",0.001,0),("noise + 2 bad matches",0.001,2)]:
        for seed in range(seeds):
            train=make_observations(TRAIN,seed=seed,noise=noise,outliers=outlier_count)
            for method in ("nominal","ols","huber"):
                p,ok,it=(NOMINAL,True,0) if method=="nominal" else fit(train,method)
                s=scores(hold,p); t=scores(train,p)
                results.append({"scenario":label,"seed":seed,"method":method,
                    "train_rms_cm":t["rms_cm"],"holdout_rms_cm":s["rms_cm"],
                    "holdout_max_cm":s["max_cm"],**pose_error(p),
                    "roll_deg":degrees(p[0]),"pitch_deg":degrees(p[1]),
                    "yaw_deg":degrees(p[2]),"height_m":p[3],"converged":ok,"iterations":it})
    return results


def summarise(rows):
    out=[]
    for scenario in dict.fromkeys(r["scenario"] for r in rows):
        for method in ("nominal","ols","huber"):
            subset=[r for r in rows if r["scenario"]==scenario and r["method"]==method]
            rms=sorted(r["holdout_rms_cm"] for r in subset)
            out.append({"scenario":scenario,"method":method,"runs":len(subset),
                "converged":sum(r["converged"] for r in subset),
                "median_train_cm":median(r["train_rms_cm"] for r in subset),
                "median_holdout_cm":median(rms),
                "p90_holdout_cm":rms[max(0, (9*len(rms)+9)//10-1)],
                "median_angle_error_deg":median(r["angle_rms_deg"] for r in subset),
                "median_height_error_cm":median(r["height_error_cm"] for r in subset)})
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds",type=int,default=40)
    p.add_argument("--output",type=Path,default=Path("."))
    args=p.parse_args()
    if not 1<=args.seeds<=1000: p.error("--seeds must be 1..1000")
    rows=run(args.seeds); summary=summarise(rows)
    args.output.mkdir(parents=True,exist_ok=True)
    with (args.output/"benchmark-trials.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader();w.writerows(rows)
    (args.output/"benchmark-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    for r in summary:
        status="no fit" if r["method"]=="nominal" else f"{r['converged']}/{r['runs']} converged"
        print(f"{r['scenario']:24} {r['method']:8} {r['median_holdout_cm']:9.3f} cm holdout RMS; p90 {r['p90_holdout_cm']:7.3f}; {status}")
    anchor=make_observations([(2,0)])
    print("Numerical Jacobian rank: anchor",rank(jacobian(anchor,NOMINAL)),
          "full grid",rank(jacobian(make_observations(TRAIN),NOMINAL)))
if __name__=="__main__": main()
