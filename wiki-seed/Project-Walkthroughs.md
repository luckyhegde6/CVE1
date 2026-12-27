# Verified Project Walkthroughs

Every implemented CVE1 project has a deterministic sample file, a runnable
command, recorded measurements, and a real-browser Playwright check. This page
is the Wiki companion to the [GitHub Pages walkthroughs](../site/project-walkthroughs.html).
All sample files are self-authored synthetic fixtures (seed `20261226`); no
external datasets or model weights are downloaded.

## How to reproduce

1. Activate the project virtual environment and run
   `python scripts/sync_site_samples.py` to place committed samples under
   `site/assets/samples/`.
2. Run `python scripts/run_sample_tests.py` to execute all project sample
   scripts and CLI examples, comparing deterministic metrics against the
   committed evidence. Record:
   [sample-test-run.json](../site/assets/samples/sample-test-run.json).
3. Serve the static site locally with
   `python -m http.server 8766 --directory site`, start the loopback tool UI
   with `python -m cve1.cli local-tools --port 8767`, then run
   `playwright-cli run-code --filename=scripts/playwright_walkthrough.js`.
   Record:
   [browser-test-report.json](../site/assets/screenshots/browser-test-report.json).

Browser screenshots below are captured from the real rendered pages, not
generated mockups.

## Project 01 — Low-light image enhancement

**Goal:** compare global histogram equalization with CLAHE on the CIE LAB
luminance channel while preserving chroma.

- **Sample:** [low-light-synthetic.png](../site/assets/samples/low-light-synthetic.png)
  (320×240), [low-light-evaluation.json](../site/assets/samples/low-light-evaluation.json),
  [full project guide](../docs/projects/01_low_light_image_enhancement.md).
- **Run:** `python scripts/generate_low_light_sample.py`,
  `python scripts/evaluate_enhancement.py`, then
  `python scripts/enhance_image.py --input docs/assets/samples/low-light-synthetic.png --output outputs/low-light-clahe.png --method clahe`.
- **Measured (EXP-001):** original L mean 40.872, p95−p05 43.0, flat noise
  3.489; global HE range 228.0, noise 5.054×, 0.138% clipped; CLAHE (2.0,
  8×8) range 76.0, noise 2.490×, 0% clipped. Raising `clip_limit` 1.0 → 4.0
  increases flat noise from ~5.8 to ~13.4.
- **Watch for:** sensor noise amplification, harsh global remapping, and tile
  boundaries. Always inspect the flat dark ROI.

![Low-light walkthrough](../site/assets/screenshots/project-01-walkthrough.png)

| Before | Global HE | CLAHE |
|---|---|---|
| ![Input](../site/assets/samples/low-light-synthetic.png) | ![Global](../site/assets/samples/low-light-global.png) | ![CLAHE](../site/assets/samples/low-light-clahe.png) |

[Visual explainer](../site/visual-explainers/histogram-equalization-clahe.html) ·
[Pages walkthrough](../site/project-walkthroughs.html#project-01)

## Project 02 — Industrial part counting and shape inspection

**Goal:** threshold parts, fill external contours so holes do not inflate the
count, label 8-connected components, classify shapes, and annotate a copy.

- **Sample:** [part-inspection-input.png](../site/assets/samples/part-inspection-input.png),
  [part-inspection-evaluation.json](../site/assets/samples/part-inspection-evaluation.json),
  [full project guide](../docs/projects/02_part_inspection.md).
- **Run:** `python scripts/evaluate_inspection.py` or
  `python -m cve1.cli inspect docs/assets/samples/part-inspection-input.png --output outputs/inspect.png --exclude-border`.
- **Measured (EXP-002):** 4/4 expected parts, count accuracy 1.0, instance
  precision/recall/F1 1.0, 17.184 ms. A washer with a hole counts once;
  touching parts merge into a single component.
- **Watch for:** touching components, border contact, noise larger than the
  morphological kernel, and camera illumination changes.

![Part inspection walkthrough](../site/assets/screenshots/project-02-walkthrough.png)

| Before | After |
|---|---|
| ![Input](../site/assets/samples/part-inspection-input.png) | ![Annotated](../site/assets/samples/part-inspection-annotated.png) |

[Visual explainer](../site/visual-explainers/contours-connected-components.html) ·
[Pages walkthrough](../site/project-walkthroughs.html#project-02)

## Project 03 — Document scanner and measurement calibration

**Goal:** refine checkerboard corners, calibrate intrinsics and distortion,
undistort, rectify a perspective document, and measure a known segment in
caller-declared units.

- **Sample:** [checkerboard-view.png](../site/assets/samples/checkerboard-view.png),
  [document-perspective.png](../site/assets/samples/document-perspective.png),
  [calibration-evaluation.json](../site/assets/samples/calibration-evaluation.json),
  [full project guide](../docs/projects/03_document_scanner.md).
- **Run:** `python scripts/evaluate_calibration.py`.
- **Measured (EXP-003):** 6-view RMS reprojection error 0.1421 px; rectified
  10.0 cm segment measured 9.975 cm (0.25% error). Intrinsics are unit-scale
  invariant; extrinsics and distances scale linearly with `square_size`.
- **Watch for:** fewer than 3 usable views, blur, wrong square units, and
  degenerate or concave document quadrilaterals.

![Calibration walkthrough](../site/assets/screenshots/project-03-walkthrough.png)

| Perspective | Rectified |
|---|---|
| ![Before](../site/assets/samples/document-perspective.png) | ![After](../site/assets/samples/document-rectified.png) |

[Visual explainer](../site/visual-explainers/camera-calibration-distortion.html) ·
[Pages walkthrough](../site/project-walkthroughs.html#project-03)

## Project 04 — Optical flow for traffic/video

**Goal:** estimate sparse Lucas–Kanade tracks and dense Farneback flow within
a roadway ROI, visualize vectors, and report endpoint error and FPS.

- **Sample:** [motion-frame.png](../site/assets/samples/motion-frame.png),
  [motion-vector-overlay.png](../site/assets/samples/motion-vector-overlay.png),
  [motion-evaluation.json](../site/assets/samples/motion-evaluation.json),
  [full project guide](../docs/projects/04_optical_flow.md).
- **Run:** `python scripts/evaluate_motion.py`.
- **Measured (EXP-005):** 117–118 corners per pair, median endpoint error
  0.0 px against a known (0, 8) px shift, stability std 0.0 px, dense mean
  ≈(−0.003, 7.940) px, mean 88.785 ms/pair (11.51 FPS CPU).
- **Watch for:** low texture, blur, large displacement, and camera motion.

![Optical flow walkthrough](../site/assets/screenshots/project-04-walkthrough.png)

| Frame | Vector overlay |
|---|---|
| ![Frame](../site/assets/samples/motion-frame.png) | ![Overlay](../site/assets/samples/motion-vector-overlay.png) |

[Visual explainer](../site/visual-explainers/optical-flow-motion-estimation.html) ·
[Pages walkthrough](../site/project-walkthroughs.html#project-04)

## Project 05 — Stereo depth and obstacle distance

**Goal:** rectify a calibrated pair, compute StereoSGBM disparity, convert to
metric depth, and mark invalid disparity as NaN rather than inventing values.

- **Sample:** [stereo-left.png](../site/assets/samples/stereo-left.png),
  [stereo-right.png](../site/assets/samples/stereo-right.png),
  [stereo-evaluation.json](../site/assets/samples/stereo-evaluation.json),
  [full project guide](../docs/projects/05_stereo_depth.md).
- **Run:** `python scripts/evaluate_stereo.py`.
- **Measured (EXP-006):** 1.26 m obstacle: interior relative error 2.528%,
  full obstacle ROI including disparity-jump ambiguity 22.089%, 25.327%
  invalid disparity marked NaN, epipolar drift 0.0 px, 177.722 ms.
- **Watch for:** textureless/saturated patches, disparity discontinuity
  ambiguity, and wrong baseline or unit metadata.

![Stereo walkthrough](../site/assets/screenshots/project-05-walkthrough.png)

![Depth visualization](../site/assets/samples/stereo-depth.png)

[Visual explainer](../site/visual-explainers/stereo-vision-depth-estimation.html) ·
[Pages walkthrough](../site/project-walkthroughs.html#project-05)

## Project 09 — Multi-object tracking

**Goal:** associate detections into persistent IDs with active/lost/finished
lifecycle, trajectory overlays, and MOTA/IDF1/HOTA evaluation.

- **Sample:** [tracking-overlay.png](../site/assets/samples/tracking-overlay.png),
  [tracking-evaluation.json](../site/assets/samples/tracking-evaluation.json),
  [full project guide](../docs/projects/09_multi_object_tracking.md).
- **Run:** `python scripts/evaluate_tracking.py`.
- **Measured (EXP-007):** 60 frames, 3 objects, occlusion, duplicates, 2 false
  positives: MOTA 0.9667, IDF1 0.9832, HOTA 0.9834, 0 ID switches, 9.350 ms
  association (≈6417 FPS association-only, excluding any detector).
- **Watch for:** crossing-induced ID swaps, long occlusions beyond `max_age`,
  and uncompensated camera motion.

![Tracking walkthrough](../site/assets/screenshots/project-09-walkthrough.png)

[Visual explainer](../site/visual-explainers/multi-object-tracking.html) ·
[Pages walkthrough](../site/project-walkthroughs.html#project-09)

## Project 10 — Visual odometry and sparse mapping

**Goal:** chain ORB + RANSAC essential-matrix poses, triangulate a capped
sparse map, detect loop closures, and report similarity-aligned trajectory
error with explicit monocular scale ambiguity.

- **Sample:** [vo-map.png](../site/assets/samples/vo-map.png),
  [vo-evaluation.json](../site/assets/samples/vo-evaluation.json),
  [full project guide](../docs/projects/10_visual_odometry_slam.md).
- **Run:** `python scripts/evaluate_vo.py`.
- **Measured (EXP-008):** 18 frames, aligned RMSE 0.0788 with fitted scale
  0.2968, reprojection error 0.2881 px, 2173 map points, 5 loop closures,
  2132.487 ms CPU.
- **Watch for:** low texture, blur, zero-parallax degeneracy, unobservable
  scale, and drift on long paths.

![Visual odometry walkthrough](../site/assets/screenshots/project-10-walkthrough.png)

[Visual explainer](../site/visual-explainers/slam-3d-reconstruction.html) ·
[Pages walkthrough](../site/project-walkthroughs.html#project-10)

## Real public-dataset samples (OpenCV, BSD)

In addition to deterministic synthetic fixtures, we smoke-tested real images
from [OpenCV sample data](https://github.com/opencv/opencv/tree/4.x/samples/data)
(BSD-3-Clause, small individual files; no dataset mirror). Provenance:
[SOURCES.md](../docs/assets/samples/real/SOURCES.md). Record:
[real-sample-test-run.json](../docs/assets/samples/real/real-sample-test-run.json) (5/5 ok).

- **Smarties (real objects)** ? inspection overlay: `python scripts/run_real_sample_tests.py`
- **left01.jpg (real checkerboard)** ? 9x6 corners detected
- **basketball1/2 (real frames)** ? dense optical flow magnitude
- **aloeL/R (real stereo pair)** ? disparity map
- **sudoku.png (real image)** ? grayscale equalization

![Smarties inspection](../site/assets/samples/real/smarties-inspected.png)
![Basketball flow](../site/assets/samples/real/basketball-flow-mag.png)
![Aloe disparity](../site/assets/samples/real/aloe-disparity.png)

## Real-browser checks

[Playwright](https://playwright.dev) verifies the rendered walkthrough page,
all seven visual guides, every OpenCV.js playground operation using the
uploaded low-light sample (including a deterministic local CLAHE fallback when
the OpenCV.js build omits `cv.createCLAHE`), and the loopback-only local media
tool UI running an enhancement on the same sample. Screenshots and exact
pass/fail results are in
[browser-test-report.json](../site/assets/screenshots/browser-test-report.json).

![OpenCV.js playground](../site/assets/screenshots/playground-walkthrough.png)
![Local tool UI](../site/assets/screenshots/local-tools-walkthrough.png)

Projects 06–08 (CNN benchmark, YOLO detection, segmentation) remain pending
because PyTorch/Ultralytics, licensed datasets, and GPU validation are not
available in this workstation environment.
