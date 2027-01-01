"""Independent geometry, observability, estimator and reproducibility checks."""
import unittest
import math
import benchmark as b

class BenchTests(unittest.TestCase):
    def test_inverse_rotation(self):
        d=(1.1,-.4,-.9)
        for pose in (b.NOMINAL,b.TRUE,(.3,-.25,.15,.8)):
            for got,want in zip(b.rotate(b.inverse_rotate(d,pose),pose),d):
                self.assertAlmostEqual(got,want,places=12)

    def test_closed_form_height(self):
        q=b.intersect((3,.5,-1),(0,0,0,.9))
        self.assertEqual(q,(2.7,.45))

    def test_closed_form_pitch(self):
        for x in (1,2,4):
            theta=math.radians(1)
            q=b.intersect((x,0,-1),(0,theta,0,1))
            self.assertAlmostEqual(q[0],1/math.tan(math.atan(1/x)-theta))

    def test_invalid_intersections(self):
        self.assertIsNone(b.intersect((1,0,0),b.NOMINAL))
        self.assertIsNone(b.intersect((1,0,1),b.NOMINAL))
        self.assertIsNone(b.intersect((1,0,-1),(0,0,0,-1)))

    def test_no_silent_dropped_intersections(self):
        o=[b.Observation((2,1),(1,0,1))]
        with self.assertRaises(ValueError): b.scores(o,b.NOMINAL)

    def test_observability(self):
        o=b.make_observations([(2,0)])
        self.assertEqual(b.rank(b.jacobian(o,b.NOMINAL)),2)
        self.assertEqual(b.rank(b.jacobian(b.make_observations(b.TRAIN),b.NOMINAL)),4)
        with self.assertRaisesRegex(ValueError,"geometry"): b.fit(o)

    def test_noiseless_recovery(self):
        train=b.make_observations(b.TRAIN)
        holdout=b.make_observations(b.HOLDOUT)
        for method in ('ols','huber'):
            p,ok,_=b.fit(train,method)
            self.assertTrue(ok)
            self.assertLess(b.scores(holdout,p)['rms_cm'],1e-5)
            for got,want in zip(p,b.TRUE): self.assertAlmostEqual(got,want,places=7)

    def test_reproducibility(self):
        a=b.make_observations(b.TRAIN,seed=42,noise=.001,outliers=2)
        self.assertEqual(a,b.make_observations(b.TRAIN,seed=42,noise=.001,outliers=2))
        self.assertNotEqual(a,b.make_observations(b.TRAIN,seed=43,noise=.001,outliers=2))

    def test_ground_holdout_independent(self):
        self.assertFalse(set(b.TRAIN)&set(b.HOLDOUT))

    def test_robust_estimator_aggregate(self):
        o=[]
        h=[]
        truth=b.make_observations(b.HOLDOUT)
        for seed in range(16):
            train=b.make_observations(b.TRAIN,seed=seed,noise=.001,outliers=2)
            o.append(b.scores(truth,b.fit(train,'ols')[0])["rms_cm"])
            h.append(b.scores(truth,b.fit(train,'huber')[0])["rms_cm"])
        self.assertLess(b.median(h), b.median(o)/3)

if __name__ == '__main__': unittest.main()
