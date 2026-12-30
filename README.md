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
- `synthetic_points.csv` and `points.json`: the same fixture in reusable formats.

This is **not a camera calibrator**: it does not estimate intrinsic or extrinsic parameters or establish vehicle release readiness. Low single-camera reprojection error does not prove that the camera-to-vehicle pose or surround-view stitching is correct. Real alignment requires independent ground-plane/overlap evidence.

All data is synthetic. No employer code, vehicle configuration, customer data or proprietary results are included. The initial browser prototype is AI-assisted; the purpose of this project is independent hands-on learning and further verification.

## Reproduce the checks

Run `node test_demo.js` with Node.js to exercise all three scenarios, verify fixture consistency and confirm that changing display magnification does not change the statistics. The script uses minimal DOM stubs; it is not a full browser or calibration validation test.

## Planned development (not yet implemented)

- Implement and test an independent numerical residual pipeline in Python, then C++.
- Estimate intrinsics and extrinsics using synthetic or self-captured calibration targets, with held-out views.
- Compare overlapping ground-plane projections across adjacent cameras.
- Add an evidence-based diagnostic assistant that proposes hypotheses with uncertainty and requires human review.

[Portfolio](https://udayamanoj.github.io/) · [LinkedIn](https://www.linkedin.com/in/connectwithmanoju/)

Run `node test_ground.js` to check nominal geometry, analytical height and pitch cases, compensation presets, invalid ray handling, and UI events with a minimal DOM stub.
