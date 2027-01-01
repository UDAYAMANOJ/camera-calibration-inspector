# Camera Calibration Inspector

A small, interactive clean-room prototype for inspecting synthetic reprojection residuals. Its purpose is to help an engineer distinguish random pixel noise, systematic offsets and individual outliers before drawing a calibration conclusion.

## Run locally

Open `index.html` in any modern browser. No installation, credentials or network requests are required.

1. Choose a residual pattern: baseline noise, systematic shift or one large outlier.
2. Examine the projected points and residual vectors in the synthetic 640 × 480 image plane.
3. Change vector magnification and confirm that the reported errors do not change.
4. Inspect the five largest point residuals and compare the statistics.

## Ground Plane & 4-DOF Lab (v0.2)

Open [ground-plane.html](https://udayamanoj.github.io/camera-calibration-inspector/ground-plane.html) from the inspector. A synthetic flat-ground model shows how assumed roll, pitch, yaw and camera height affect ground intersections, with fixed observed rays and known nominal intrinsics. Choose individual-error presets, pitch/height and roll/yaw compensation, or all four DOF. Animate the transition, compare the 2 m reference anchor against RMS over 15 ground points, and inspect side-view ray geometry and near/far errors.

The model uses a right-handed vehicle-aligned frame (forward x, left y, up z), rotation order Rz(yaw) Ry(-pitch) Rx(roll), and ray-plane intersection. It illustrates partial/anchor-specific compensation; it does not estimate pose or perform real multi-camera stitching.

## Pose Recovery Benchmark (v0.3)

[**Open the benchmark report**](https://udayamanoj.github.io/camera-calibration-inspector/benchmark-report.html). Unlike the sensitivity-only lab above, the new dependency-free Python benchmark solves a constrained four-parameter **synthetic** camera-to-ground pose recovery problem. It compares the wrong nominal pose, ordinary least-squares (OLS) and robust Huber-loss fitting. Use this to distinguish low training residual from reliable spatial predictions.

### Reproduce

Python 3.10+ (standard library only), Node.js for the pre-existing UI tests:

```sh
python benchmark.py --seeds 40
python -m unittest -v test_benchmark
python render_benchmark.py
node test_demo.js
node test_ground.js
```

The first command creates trial-level CSV and summary JSON as `benchmark-trials.csv` and `benchmark-summary.json`; the renderer uses that summary to regenerate `benchmark-report.html` for offline viewing. The committed report uses seeds 0–39. Open either existing HTML entry point or the benchmark report directly. Tests cover the independent geometry, rank-deficient observations, invalid intersections, exact noiseless pose recovery, seeded reproducibility, separate holdout and robust-vs-OLS aggregate performance.

### Experiment

1. Choose an artificial true pose: roll +1.2°, pitch −1.0°, yaw +2.0°, height 0.94 m. The initial pose is the nominal 0°, 0°, 0°, 1 m.
2. Generate a camera-frame ray to each known world point by applying the inverse of the true rotation to (x, y, −h) and normalizing. This assumes the intrinsic mapping from observations to rays is already known.
3. Perturb each normalized ray with Gaussian direction noise (component standard deviation 0.001 before renormalization). In the corrupted scenario, alter two seeded training rays substantially to simulate false landmark associations. These are **not pixel-level calibrated noise measurements**.
4. Fit using 15 landmarks on a distributed grid (1–5 m forward, −1 to +1 m lateral); evaluate the learned pose using 15 separate noiseless holdout landmarks, all at different locations from training. Holdout geometry isolates pose error rather than reproducing measurement noise. Report training and holdout RMS, 90th-percentile holdout RMS across seeds, and parameter errors.

### Model and observability

Using the same right-handed forward/left/up axes as the ground-plane lab,

```
R = Rz(yaw) Ry(-pitch) Rx(roll)
d' = R d
q(p,d) = -h (d'x, d'y) / d'z, valid only for h > 0 and d'z < 0
r_i = q(p,d_i) - known_ground_point_i
```

The estimator minimizes a sum over 2D landmark error magnitudes. OLS uses half the squared magnitude; Huber uses that same quadratic region for errors up to 2.5 cm and linear growth past it. The 2.5 cm transition is an illustrative synthetic hyperparameter, not a road-vehicle threshold. Implementation uses damped Gauss–Newton, finite-difference Jacobians and iteratively reweighted least-squares, with a backtracking line search. Invalid intersections are rejected; points are never silently removed to lower RMS.

The Jacobian has four columns and two rows per observation. The reference anchor alone has rank 2; the full grid has rank 4 for the tested configuration. A locally full-rank Jacobian does not guarantee a unique global pose or good numerical conditioning. The benchmark refuses to fit an underdetermined landmark configuration.

### Results, seeds 0–39

| Scenario | Nominal median holdout RMS (cm) | OLS median (cm) | Huber median (cm) | OLS/HUBER P90 (cm) |
|---|---:|---:|---:|---:|
| Exact rays | 67.05 | 0.00 | 0.00 | 0.00 / 0.00 |
| Direction noise | 67.05 | 0.69 | 0.71 | 1.63 / 1.66 |
| Noise + 2 bad matches | 67.05 | 10.20 | 1.19 | 29.51 / 2.94 |

With corrupt observations, robust fitting improves median held-out RMS from 10.20 cm to 1.19 cm for this synthetic setup, but with only Gaussian noise it is marginally worse than OLS. All runs are reported: OLS converged for 35/40 corrupt trials and Huber for 40/40; noisy clean-match Huber converged for 39/40. Nonconverged trials retain their final iterate and are included in the reported metrics. No inference about field calibration safety, real vehicle release thresholds or algorithms in an OEM implementation follows from this benchmark.

### Limitations and next independent learning steps

- Exact known intrinsics, flat ground, fixed camera centre in x/y and noiseless ground reference positions; no optical distortion, temporal offset, road slope, moving objects or real stitching.
- Synthetic outliers are deliberately injected, and no real calibration fixture or vehicle is evaluated.
- Independently capture a checkerboard and evaluate held-out image reprojection; assess absolute ground-landmark errors and genuine multi-camera overlap afterwards. Do not generalize this synthetic pose solver to those problems.

## Intrinsic & Stitching Lab (v0.4)

Open [intrinsic-stitching.html](https://udayamanoj.github.io/camera-calibration-inspector/intrinsic-stitching.html). Two adjacent synthetic fisheye cameras observe the same 25 flat-ground landmarks. Keep observed image pixels and camera rotations fixed while adjusting assumed focal length, principal point and the radial distortion coefficient; optionally change front-camera height or apply identical intrinsic bias to both cameras.

The simplified radial mapping is r = f(θ + kθ³), with a numerically inverted monotonic radial function. The browser compares reference image-plane reprojection RMS (pixels), absolute ground RMS for each camera on the common valid landmark subset (cm), overlap RMS and maximum mismatch (cm). Missing ground intersections and points outside the plot are counted. Synthetic baseline has zero error up to numerical precision. Individual presets demonstrate the difference between camera-specific and shared intrinsic bias, as well as intrinsic/extrinsic compensation.

This is sensitivity analysis with known synthetic poses and correspondences, not real multi-camera image stitching, intrinsic parameter estimation or a vehicle-release test. Run `node test_intrinsic.js` to verify fixed observations, baseline, parameter perturbations, height scaling, both-camera mode, invalid intersections and UI events.

## How it works

For each projected point (u, v) and corresponding observed point (u′, v′), the error is the Euclidean distance in pixels:

`e = sqrt((u′ - u)^2 + (v′ - v)^2)`

The dashboard reports RMS, median and maximum error across all 12 points in a scenario. Display vectors can be magnified without modifying the underlying measurements.

| Synthetic scenario | RMS (px) | Median (px) | Max (px) |
|---|---:|---:|---:|
| Baseline | 0.34 | 0.34 | 0.41 |
| Systematic shift | 2.91 | 2.87 | 3.28 |
| One large outlier | 2.37 | 0.34 | 8.14 |

Notice how the outlier case has a lower RMS than the systematic shift but a much larger maximum. The median is much less sensitive to a single extreme residual. These are synthetic illustrations, not vehicle acceptance criteria.

## Data and scope

- `index.html`: dependency-free interactive browser prototype with an embedded artificial fixture.
- `ground-plane.html`: 4-DOF sensitivity lab.
- `intrinsic-stitching.html`, `test_intrinsic.js`: synthetic intrinsic / cross-camera ground-alignment lab and regression checks.
- `benchmark.py`, `test_benchmark.py`, `render_benchmark.py`: independent numerical experiment, tests and report renderer.
- `benchmark-trials.csv` and `benchmark-summary.json`: machine-readable deterministic synthetic results.
- `synthetic_points.csv` and `points.json`: the same fixture in reusable formats.

This is **not a production camera calibrator**: it does not estimate real camera intrinsics or extrinsics or establish vehicle release readiness. Low single-camera reprojection error does not prove that the camera-to-vehicle pose or surround-view stitching is correct. Real alignment requires independent ground-plane/overlap evidence.

All data is synthetic. No employer code, vehicle configuration, customer data or proprietary results are included. The initial browser prototype is AI-assisted; the purpose of this project is independent hands-on learning and further verification.

## Reproduce the checks

Run `node test_demo.js` with Node.js to exercise all three scenarios, verify fixture consistency and confirm that changing display magnification does not change the statistics. The script uses minimal DOM stubs; it is not a full browser or calibration validation test.

## Planned development (not yet implemented)

- Implement and test an independent numerical residual pipeline in Python, then C++.
- Estimate intrinsics using synthetic or self-captured checkerboard calibration targets, with held-out image views. Extend the current constrained synthetic ground-pose estimator to real measured observations.
- Extend synthetic adjacent-camera ground projection comparisons to independently captured images and surveyed landmarks.
- Add an evidence-based diagnostic assistant that proposes hypotheses with uncertainty and requires human review.

[Portfolio](https://udayamanoj.github.io/) · [LinkedIn](https://www.linkedin.com/in/connectwithmanoju/)

Run `node test_ground.js` to check nominal geometry, analytical height and pitch cases, compensation presets, invalid ray handling, and UI events with a minimal DOM stub.

