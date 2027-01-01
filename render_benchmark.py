"""Generate the static, offline-friendly benchmark report from benchmark-summary.json."""
import json
from pathlib import Path
from html import escape
root=Path(__file__).resolve().parent
data=json.loads((root/"benchmark-summary.json").read_text())
rows=[]
for d in data:
    convergence="—" if d["method"]=="nominal" else f'{d["converged"]}/{d["runs"]}'
    rows.append(f'<tr><th scope="row">{escape(d["scenario"])}</th><td>{escape(d["method"])}</td>'
        f'<td>{d["median_train_cm"]:.2f}</td><td>{d["median_holdout_cm"]:.2f}</td>'
        f'<td>{d["p90_holdout_cm"]:.2f}</td><td>{d["median_angle_error_deg"]:.3f}</td>'
        f'<td>{d["median_height_error_cm"]:.2f}</td><td>{convergence}</td></tr>')
vals={d["method"]:d["median_holdout_cm"] for d in data if d["scenario"]=="noise + 2 bad matches"}
bars=[]
for method in ("nominal","ols","huber"):
    value=vals[method]
    bars.append(f'<div class="barrow"><span>{escape(method)}</span><div class="track"><div class="bar {method}" style="width:{max(0.1,value/max(vals.values())*100):.4f}%"></div></div><strong>{value:.2f} cm</strong></div>')
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pose Recovery Benchmark | Camera Calibration Inspector</title>
<style>
:root{color-scheme:dark;--bg:#101718;--panel:#172324;--line:#354749;--mint:#a4efd1;--text:#e9f1ef;--muted:#a9beb9;--orange:#ffcc83}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 system-ui,sans-serif}main{max-width:1080px;margin:auto;padding:clamp(14px,4vw,36px)}a{color:var(--mint)}h1,h2{line-height:1.2}h1{font-size:clamp(1.8rem,4vw,2.8rem)}h2{font-size:1.2rem}.tag{color:var(--mint);font:700 .78rem ui-monospace,monospace;letter-spacing:.08em}.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px;margin:14px 0}p{color:var(--muted)}strong{color:var(--mint)}.tablewrap{overflow-x:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid var(--line)}th:first-child,td:first-child,td:nth-child(2){text-align:left}thead th{font-size:.83rem}tbody th{font-weight:500}.barrow{display:grid;grid-template-columns:65px 1fr 85px;align-items:center;gap:10px;margin:.75rem 0}.track{height:14px;background:var(--bg);border-radius:3px}.bar{height:14px;border-radius:3px;background:#95a6a4}.bar.ols{background:var(--orange)}.bar.huber{background:var(--mint)}pre{overflow:auto;background:var(--bg);padding:12px}code{color:var(--mint)}.note{border-left:3px solid var(--orange);padding-left:12px}:focus-visible{outline:3px solid var(--orange)}
</style><main><header><a href="index.html">← Pixel Residual Inspector</a> · <a href="ground-plane.html">Ground Plane Lab</a><div class="tag">CLEAN-ROOM BENCHMARK · 03 / POSE RECOVERY</div><h1>Can a camera pose be recovered from ground landmarks?</h1><p>Reproducible synthetic experiment: compare nominal assumptions, ordinary least-squares (OLS) and a robust Huber-loss fit of four pose parameters. The browser lessons remain intact; this is a separately executable numerical benchmark.</p></header>
<section class="panel"><h2>1. When some matches are wrong</h2><p>Median held-out RMS ground error, __SEEDS__ deterministic random seeds. Lower is better; neither algorithm sees the held-out landmarks during fitting.</p>"""+''.join(bars)+"""<p class="note">Both fits use the same observations and start pose. Huber downweights large landmark residuals; it is not perfect outlier rejection. In clean observations ordinary least-squares is appropriate.</p></section>
<section class="panel"><h2>2. Quantitative results (synthetic)</h2><div class="tablewrap"><table><thead><tr><th scope="col">Scenario</th><th scope="col">Method</th><th scope="col">Median train RMS (cm)</th><th scope="col">Median held-out RMS (cm)</th><th scope="col">P90 held-out RMS (cm)</th><th scope="col">Angle RMS error (°)</th><th scope="col">Height error (cm)</th><th scope="col">Converged</th></tr></thead><tbody>"""+''.join(rows)+"""</tbody></table></div><p>Held-out landmarks are independent synthetic ground truth without ray noise; these errors isolate the fitted pose rather than sensor repeatability. Failed convergence runs are included in the table, not filtered out. Angle and height errors are medians across seeds.</p><p><a href="benchmark-trials.csv">Download trial-level CSV</a> · <a href="benchmark-summary.json">Summary JSON</a></p></section>
<section class="panel"><h2>3. Why one seam point is not enough</h2><p>The local Jacobian of the 2D landmark residual has four columns (roll, pitch, yaw, height). A single reference point supplies two scalar residuals, giving rank 2. The distributed 15-point grid has rank 4 in this synthetic model. Rank is local and does not prove good conditioning or global uniqueness.</p><p>True pose: roll +1.2°, pitch −1°, yaw +2°, height 0.94 m. Initial pose: zero angles and height 1 m. Training grid: x = 1–5 m, y = −1, 0, 1 m. The separate validation grid uses interleaved longitudinal and lateral positions.</p><p>For camera-frame ray d, rotate it by Rz(yaw) Ry(−pitch) Rx(roll). If its z component is negative, the ground intersection is −h/dz · (dx,dy). Minimize the distance between this intersection and the known landmark; Huber loss uses a synthetic 2.5 cm transition threshold. All observations must be valid.</p></section>
<section class="panel"><h2>4. Reproduce and extend</h2><pre><code>python benchmark.py --seeds 40
python -m unittest -v test_benchmark
python render_benchmark.py
node test_demo.js
node test_ground.js</code></pre><p>Python standard library only, Node.js for the existing browser checks. This benchmark assumes known intrinsics, static flat ground, independent landmarks, and no road slope or synchronized multi-camera data. It does not estimate intrinsics, model lens distortion, implement stitching or provide vehicle acceptance thresholds.</p><p><a href="https://github.com/UDAYAMANOJ/camera-calibration-inspector">View source repository and README</a></p></section><p>AI-assisted educational clean-room project. No customer, employer or vehicle data.</p></main></html>"""
(root/"benchmark-report.html").write_text(html.replace("__SEEDS__",str(data[0]["runs"]))+"\n")
print("Rendered benchmark-report.html")
