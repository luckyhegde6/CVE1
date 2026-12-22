# CVExp1 Engineering TODO

> Updated: 2026-12-23  
> Delivery rule: complete **one milestone at a time**. Do not start the next
> implementation until the current milestone's code, tests, documentation,
> sample evidence, and PR review are complete.

## Program-level engineering workflow

- [ ] Confirm the problem statement, target user, real-world use case, and
      measurable success criteria.
- [ ] Research at least one practical project/tutorial and the official library
      documentation; record links, relevant ideas, and limitations.
- [ ] Write requirements, architecture, data flow, functional mapping, algorithm
      explanation, and pseudocode before implementation.
- [ ] Identify input/output contracts, configuration, dependencies, and
      reproducibility requirements.
- [ ] Implement reusable package code; keep scripts thin and config-driven.
- [ ] Add deterministic sample fixtures and tests for normal, boundary, and
      invalid inputs.
- [ ] Add visual evidence (before/after, intermediate stages, diagrams, or
      annotated outputs) under `docs/assets/`.
- [ ] Add a GitHub Pages explainer and Wiki-seed entry when the milestone adds a
      new concept or workflow.
- [ ] Record experiment ID, environment, parameters, metrics, observations,
      limitations, and next steps in `docs/experiments.md`.
- [ ] Run pytest, Ruff, static-site validation, JavaScript checks (if changed),
      and security guardrails; record actual results.
- [ ] Update README/portal navigation and this TODO; open a focused PR.
- [ ] Verify CI, review the diff, and wait for explicit merge authorization.

## Current iteration — Project 01: Low-light image enhancement

**Status:** In progress — design/research and implementation are being added in
this iteration. Existing grayscale histogram equalization and CLAHE primitives
are already available in `src/cve1/processing.py`; this project adds a
color-preserving, end-to-end workflow around luminance.

- [ ] Define requirements and acceptance criteria for low-light enhancement.
- [ ] Document the real-world workflow, architecture, component/function map,
      math, pseudocode, and step-by-step execution.
- [ ] Implement color-preserving global equalization and CLAHE on LAB L channel.
- [ ] Add CLI arguments for input/output, method, clip limit, and tile grid.
- [ ] Validate unreadable images, invalid parameters, output path, and write
      failures with actionable errors.
- [ ] Add synthetic fixtures and unit tests for grayscale/BGR, dimensions,
      dtype, range, color preservation, and invalid options.
- [ ] Add a reproducible sample run and before/after/histogram assets.
- [ ] Compare original, global equalization, and CLAHE; explain over-enhancement,
      noise amplification, and parameter trade-offs.
- [ ] Add a small real-world evaluation protocol (low-light scene set; no
      unsupported claims about objective quality).
- [ ] Link the implementation guide from the visual lesson, learning portal,
      and Wiki seed.
- [ ] Run full CI/security checks and record evidence.
- [ ] Open PR and complete review before marking this project done.

## Ordered practical-project roadmap

Each project uses the program-level workflow above. The project guides must
include requirements, architecture, data flow, function-to-operation mapping,
math, pseudocode, implementation, tests, expected outputs, failure modes,
metrics, and references.

### 01 — Low-light image enhancement (histogram equalization + CLAHE)
- [ ] Complete Project 01 implementation and verification (current iteration).
- [ ] Add a small image-enhancement experiment report and compare methods.

### 02 — Industrial part counting and shape inspection (contours + connected components)
- [ ] Define inspection scenario, foreground assumptions, and count/shape criteria.
- [ ] Implement preprocessing, thresholding, morphology, contour extraction,
      connected-component labeling, filtering, and annotated reporting.
- [ ] Test touching objects, holes, border-touching objects, noise, and empty masks.
- [ ] Report count accuracy, precision/recall for object instances, and runtime.

### 03 — Document scanner and measurement calibration (camera calibration + distortion)
- [ ] Define checkerboard capture protocol and calibration acceptance criteria.
- [ ] Implement corner detection, sub-pixel refinement, calibration, reprojection
      error, undistortion, and perspective rectification.
- [ ] Test insufficient views, blur, poor checkerboard coverage, and wrong
      square-size units.
- [ ] Report reprojection error and before/after geometric evidence.

### 04 — Motion analysis for traffic/video (optical flow)
- [ ] Define frame source, motion ROI, frame-rate assumptions, and use case.
- [ ] Implement sparse Lucas–Kanade and dense Farneback flow; visualize vectors.
- [ ] Test low texture, occlusion, large displacement, camera motion, and blur.
- [ ] Report endpoint/error proxies, stability, and processing FPS.

### 05 — Stereo depth and obstacle distance (stereo vision)
- [ ] Define calibrated stereo pair, baseline, rectification, and target range.
- [ ] Implement disparity estimation, invalid-disparity handling, and depth
      conversion with documented units.
- [ ] Test textureless regions, occlusion, reflective surfaces, and calibration drift.
- [ ] Report disparity/depth error against known reference distances.

### 06 — Image classification benchmark (CNN architecture comparison)
- [ ] Select a licensed dataset and establish leakage-safe train/validation/test splits.
- [ ] Implement a reproducible PyTorch baseline and compare selected CNN families.
- [ ] Add training curves, confusion matrix, per-class metrics, and checkpoint metadata.
- [ ] Compare accuracy, parameter count, latency, memory, and GTX 1650 constraints.

### 07 — Real-time object detection application (YOLO)
- [ ] Define target classes, dataset/license, annotation format, and deployment target.
- [ ] Implement dataset validation, training/fine-tuning, validation, inference,
      confidence/IoU tuning, and export.
- [ ] Test small objects, occlusion, class imbalance, false positives, and drift.
- [ ] Report mAP50, mAP50-95, precision, recall, latency, and FPS.

### 08 — Road-scene / industrial defect segmentation
- [ ] Define semantic vs instance segmentation requirements and mask schema.
- [ ] Implement dataset pipeline, baseline model, training, inference, and overlays.
- [ ] Test class imbalance, thin structures, boundary ambiguity, and empty masks.
- [ ] Report per-class IoU, mean IoU, Dice, and inference performance.

### 09 — Multi-object vehicle/person tracking
- [ ] Define detector, tracker, identity persistence, and video evaluation protocol.
- [ ] Implement detection-to-track association, lifecycle, lost-track recovery,
      and trajectory visualization.
- [ ] Test crossings, occlusions, camera motion, duplicate IDs, and re-entry.
- [ ] Report ID switches, IDF1/HOTA (where supported), MOTA, and FPS.

### 10 — Visual odometry, SLAM, and 3D reconstruction
- [ ] Define sensor assumptions, coordinate frames, calibration, and map outputs.
- [ ] Implement feature extraction/matching, motion estimation, pose graph/map
      stages, and a reproducible dataset runner.
- [ ] Test low texture, motion blur, scale ambiguity, loop closure, and drift.
- [ ] Report trajectory error, reprojection error, map quality, and runtime.

## Platform and learning portal follow-ups

- [ ] Browser-smoke-test OpenCV.js playground runtime and all operations.
- [ ] Add a reproducible notebook for the playground's Python reference pipeline.
- [ ] Add CLI argument tests and environment verification tests.
- [ ] Verify GitHub Pages deployment and live navigation after content changes.
- [ ] Verify actual GitHub Wiki pages and links after publishing changes.

## Completed foundation

- [x] Bootstrap package, CLI, tests, docs, learning portal, and CI.
- [x] Add repository engineering guidance, configuration, and commit guardrails.
- [x] Merge PR #4: foundational visual learning portal and Wiki seed.
- [x] Merge PR #5: ten advanced visual explainers, OpenCV.js playground,
      histogram/CLAHE/contour/component primitives, tests, README and navigation.
