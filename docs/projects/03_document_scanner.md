# Project 03 — Document scanner and measurement calibration

> Status: implemented and verified offline (EXP-003)
> Track: classical computer vision · camera calibration · perspective geometry
> Primary output: calibrated camera model, undistortion, and metric document rectification

![Calibration and rectification flow](../assets/diagrams/calibration-rectification.svg)

## Goal

Calibrate a camera from multiple checkerboard views, measure reprojection error,
undistort frames, and rectify a perspective document to a front-parallel view
with a documented pixel-to-unit scale for distance measurement.

## Capture protocol and acceptance criteria

- **Board:** `(9, 6)` inner-corner checkerboard with square side `square_size`
  in an explicitly declared `square_unit` (e.g. `1.0 cm`).
- **Views:** at least 3 distinct, sharp, non-occluded views; cover the centre
  and edges and include varied tilt angles. Keep total views bounded (≤ 20) for
  deterministic CPU runtime.
- **Quality:** reject captures where corner detection fails or blur prevents
  reliable sub-pixel refinement; report the number of usable views.
- **Acceptance:** mean reprojection error ≤ 1.0 px on the synthetic calibration
  set; rectified known-length segment within 2% of its declared length;
  input images are never modified.

## Plan and verification

1. **Implement `src/cve1/calibration.py`** → `CalibrationConfig`,
   `CalibrationResult`, checkerboard detection with sub-pixel refinement,
   `calibrate_camera`, `undistort_image`, `rectify_document`, and
   `measure_distance`. Verify with deterministic synthetic views in tests.
2. **Test required failure modes** → insufficient views, blurred board, poor
   checkerboard coverage, wrong square-size units, degenerate document quad,
   and invalid config. Verify by `pytest -q`.
3. **Generate geometric evidence** → `scripts/evaluate_calibration.py` produces
   before/after rectification images, reprojection error, and measured segment
   length in declared units (EXP-003).
4. **Document and verify** → Visual explainer, decisions, experiment record,
   navigation, `pytest`, `ruff`, site and sensitive checks.

## Decisions — trade-off — impact

### Synthetic calibration views with known geometry

- **Decision:** Generate deterministic checkerboard views with known homography
  ground truth for calibration and measurement tests; no physical camera images
  are downloaded or committed.
- **Trade-off:** Real lens distortion, motion blur, and menu/print checkerboard
  artifacts are not represented.
- **Impact:** Reproducible verification of corner detection, reprojection
  error, and metric scaling; real capture validation remains required before
  deployment.
- **Alternatives:** Using an uncalibrated homography alone would skip lens
  distortion correction and the documented square-size unit contract.

### Explicit square-unit contract

- **Decision:** `square_size` is a positive float paired with a caller-supplied
  `square_unit` string; calibration reports distance in that same unit and
  never guesses whether the input was millimetres or metres.
- **Trade-off:** A wrong unit produces proportionally wrong metric distances
  that calibration cannot detect.
- **Impact:** Failures are explicit and traceable to capture metadata instead of
  silent 100× scaling errors. Camera intrinsics are invariant to object-unit
  scale while translation vectors and reported distances scale linearly with
  `square_size`.

## Recorded verification (EXP-003)

![Rectified document](assets/samples/document-rectified.png)

Run `python scripts/evaluate_calibration.py` to regenerate the six synthetic
distorted checkerboard views, the perspective document, and
[calibration measurements](assets/samples/calibration-evaluation.json).
Recovered mean RMS reprojection error was **0.1421 px** (per-view 0.0634–0.2409 px)
from 6 views; a 10.0 cm marked segment measured **9.975 cm** (0.25% error)
after rectification. Before/after images are in `docs/assets/samples/`.
`tests/test_calibration.py` covers insufficient views, blur, mismatched sizes,
wrong square units, degenerate quads, and invalid configurations.

## Deliberately out of scope

- Auto-detecting the document quadrilateral in an arbitrary scene (the caller
  supplies ordered corners); interactive GUI capture.
- Fisheye models, stereo calibration, and real camera intrinsic calibration
  from physical captures.
