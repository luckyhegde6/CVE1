# Project 05 — Stereo depth and obstacle distance

> Status: implemented and verified offline (EXP-006)
> Track: classical computer vision · stereo geometry · disparity/depth
> Primary output: calibrated stereo disparity, invalid-aware depth map, error report

![Stereo depth flow](../assets/diagrams/stereo-depth-flow.svg)

## Goal

Estimate disparity from a calibrated stereo pair, convert disparity to metric
depth using a documented baseline and focal length, handle invalid disparity
explicitly, and measure depth error against known reference distances.

## Stereo contract and target range

- **Calibration:** caller supplies intrinsics `K1, K2`, distortion `D1, D2`,
  rotation `R`, translation `T` (metres), and image size; `cv2.stereoRectify`
  produces rectification maps and the reprojection matrix `Q`.
- **Baseline:** `baseline = ||T||` in metres (default 0.12 m, about a small
  stereo rig); `focal_px` from the rectified projection. Depth `Z = baseline *
  focal_px / disparity` in metres.
- **Target range:** `[min_depth, max_depth]` (default 0.2–20.0 m); disparities
  below `invalid_disparity_threshold` or outside the depth range become `NaN`
  rather than fabricated distances.
- **Drift check:** vertical epipolar mismatch of matched rectified features is
  reported as `calibration_drift_px` and flagged when above tolerance.

## Plan and verification

1. **Implement `src/cve1/stereo.py`** → `StereoConfig`, `StereoCalibration`,
   `StereoResult`, rectification, StereoSGBM disparity, invalid-depth mask,
   drift estimate, and `evaluate_depth`. Verify with deterministic pairs.
2. **Test required failure modes** → textureless regions, occlusion, saturated
   reflective patches, calibration drift, wrong baseline, invalid config.
   Verify by `pytest -q`.
3. **Generate evidence** → `scripts/evaluate_stereo.py` writes a known-distance
   synthetic obstacle pair, disparity/depth overlays, and JSON error metrics
   (EXP-006).
4. **Document and verify** → Visual explainer, decision, experiment record,
   navigation, `pytest`, `ruff`, site and sensitive checks.

## Decisions — trade-off — impact

### Explicit invalid disparity and unit contract

- **Decision:** Mark low-confidence disparity (uniqueness/speckle filters,
  near-zero disparity, or out-of-range depth) as `NaN` with a `valid_mask`,
  and require baseline/focal inputs in metres and pixels.
- **Trade-off:** Depth maps have holes in textureless or occluded regions.
- **Impact:** No invented obstacle distances; downstream consumers can refuse
  or inpaint explicitly instead of trusting a filled value.
- **Alternatives:** Filling invalid pixels with a constant or median depth was
  rejected because it hides occlusion and reflective-surface failures.

### StereoSGBM on rectified pairs

- **Decision:** Use OpenCV's CPU StereoSGBM with bounded disparity range,
  uniqueness ratio, and speckle filtering; no learned stereo network.
- **Trade-off:** Sensitive to calibration drift and repeated textures.
- **Impact:** Reproducible CPU-only baseline with measurable error and
  explicit drift reporting.

## Recorded verification (EXP-006)

![Depth visualization](assets/samples/stereo-depth.png)

Run `python scripts/evaluate_stereo.py` to regenerate the synthetic rectified
pair, disparity/depth visuals, and
[stereo measurements](assets/samples/stereo-evaluation.json). For an obstacle
at **1.26 m** (40 px disparity, 0.12 m baseline, 420 px focal), interior depth
error was **2.528%** (median absolute error 0.0 m, mean predicted 1.292 m)
while the full obstacle ROI including the disparity-jump transition band had
**22.089%** mean relative error; invalid disparity covered 25.327% of the
frame. Processing time was 177.722 ms at 320×240 on CPU. `tests/test_stereo.py`
covers metric conversion, textureless/saturated invalid regions, rectification,
drift detection, wrong baseline, and invalid configuration.

## Deliberately out of scope

- End-to-end multi-camera SLAM, dynamic obstacle tracking, and temporal
  disparity fusion.
- Learned stereo matching networks and sub-pixel disparity refinement.
