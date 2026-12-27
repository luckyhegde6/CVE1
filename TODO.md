# CVExp1 Engineering TODO

> Updated: 2026-12-25
> Delivery rule: complete **one milestone at a time**. Do not start the next
> implementation until the current milestone's code, tests, documentation,
> sample evidence, and PR review are complete.

## Program-level engineering workflow

- [ ] Confirm the problem statement, target user, real-world use case, and
      measurable success criteria.
- [x] Research practical tutorials and official library documentation; record
      source links, applicable ideas, and limitations for Project 01.
- [x] Write Project 01 requirements, architecture, data flow, function mapping,
      mathematical explanation, and pseudocode.
- [ ] Identify input/output contracts, configuration, dependencies, and
      reproducibility requirements for each future project.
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

**Status:** Implementation added; local/CI verification and evidence remain
pending. Existing grayscale histogram equalization and CLAHE primitives are
reused from `src/cve1/processing.py`.

- [x] Define low-light enhancement requirements and acceptance criteria.
- [x] Document real-world workflow, architecture, component/function map,
      mathematics, pseudocode, evaluation, and failure modes.
- [x] Implement color-preserving global equalization and CLAHE on LAB L channel
      in `src/cve1/enhancement.py`.
- [x] Add CLI arguments for input/output, method, clip limit, and tile grid in
      `scripts/enhance_image.py`.
- [x] Add unit tests for grayscale/BGR, dimensions, dtype, range, invalid image
      shape, invalid method, and CLAHE parameter validation.
- [x] Run the new tests, Ruff, and complete CI; record actual outputs.
      PR CI run #50: 32 tests passed, Ruff passed, 282 local references across
      27 HTML pages validated, Node syntax checks passed, and Security
      Guardrails run #42 passed.
- [x] Add a reproducible run with a deterministic, self-authored synthetic
      low-light image and save before/after/histogram assets (EXP-001).
- [x] Compare original, global equalization, and CLAHE; explain
      over-enhancement, noise amplification, and parameter trade-offs.
- [x] Run the documented evaluation protocol on the synthetic fixture; avoid
      unsupported objective-quality claims. A licensed real photograph and
      downstream detector/OCR comparison remain a follow-up experiment.
- [x] Link implementation guide from the visual lesson, lesson source index,
      README, and Wiki-seed practical projects. The Pages lesson links directly
      to the guide.
- [ ] Open PR, review complete diff, and verify CI before marking this project
      done.

## Ordered practical-project roadmap

Each project uses the program-level workflow above. Guides must include
requirements, architecture, data flow, function-to-operation mapping, math,
pseudocode, implementation, tests, expected outputs, failure modes, metrics,
and research references.

### 01 — Low-light image enhancement (histogram equalization + CLAHE)
- [x] Record experiment and compare global HE against CLAHE (EXP-001).
- [ ] Verify PR CI and mark Project 01 done after review.

### 02 — Industrial part counting and shape inspection (contours + connected components)
Reference starting point: [GeeksforGeeks OpenCV tutorial](https://www.geeksforgeeks.org/python/opencv-python-tutorial/) (contours, thresholding, morphology, and object-counting examples).
- [x] Define inspection scenario, foreground assumptions, and count/shape criteria.
- [x] Implement preprocessing, thresholding, morphology, contour extraction,
      connected-component labeling, filtering, and annotated reporting.
- [x] Test touching objects, holes, border-touching objects, noise, and empty masks.
- [x] Report count accuracy, precision/recall for object instances, and runtime
      on a deterministic synthetic scene (EXP-002).

### 03 — Document scanner and measurement calibration (camera calibration + distortion)
- [x] Define checkerboard capture protocol and calibration acceptance criteria.
- [x] Implement corner detection, sub-pixel refinement, calibration, reprojection
      error, undistortion, and perspective rectification.
- [x] Test insufficient views, blur, poor checkerboard coverage, and wrong
      square-size units.
- [x] Report reprojection error and before/after geometric evidence (EXP-003).

### 04 — Motion analysis for traffic/video (optical flow)
- [x] Define frame source, motion ROI, frame-rate assumptions, and use case.
- [x] Implement sparse Lucas–Kanade and dense Farneback flow; visualize vectors.
- [x] Test low texture, occlusion, large displacement, camera motion, and blur.
- [x] Report endpoint/error proxies, stability, and processing FPS (EXP-005).

### 05 — Stereo depth and obstacle distance (stereo vision)
- [x] Define calibrated stereo pair, baseline, rectification, and target range.
- [x] Implement disparity estimation, invalid-disparity handling, and depth
      conversion with documented units.
- [x] Test textureless regions, occlusion, reflective surfaces, and calibration drift.
- [x] Report disparity/depth error against known reference distances (EXP-006).

### 06 — Image classification benchmark (CNN architecture comparison)
Reference starting point: [DataCamp computer-vision project ideas](https://www.datacamp.com/blog/computer-vision-projects) (traffic-sign recognition and plant-disease classification workflows; independently validate dataset licensing and splits).
- [ ] Select a licensed dataset and establish leakage-safe train/validation/test splits.
- [ ] Implement a reproducible PyTorch baseline and compare selected CNN families.
- [ ] Add training curves, confusion matrix, per-class metrics, and checkpoint metadata.
- [ ] Compare accuracy, parameter count, latency, memory, and GTX 1650 constraints.

### 07 — Real-time object detection application (YOLO)
Reference starting points: [Ultralytics detection task guide](https://docs.ultralytics.com/tasks/detect/), [Python usage](https://docs.ultralytics.com/usage/python/), and [configuration reference](https://docs.ultralytics.com/usage/cfg/).
- [ ] Define target classes, dataset/license, annotation format, and deployment target.
- [ ] Implement dataset validation, training/fine-tuning, validation, inference,
      confidence/IoU tuning, and export.
- [ ] Test small objects, occlusion, class imbalance, false positives, and drift.
- [ ] Report mAP50, mAP50-95, precision, recall, latency, and FPS.

### 08 — Road-scene / industrial defect segmentation
Reference starting point: [Ultralytics segmentation and tracking guide](https://docs.ultralytics.com/guides/instance-segmentation-and-tracking/) for instance masks and tracking integration; compare with a semantic-segmentation baseline.
- [ ] Define semantic vs instance segmentation requirements and mask schema.
- [ ] Implement dataset pipeline, baseline model, training, inference, and overlays.
- [ ] Test class imbalance, thin structures, boundary ambiguity, and empty masks.
- [ ] Report per-class IoU, mean IoU, Dice, and inference performance.

### 09 — Multi-object vehicle/person tracking
Reference starting point: [Ultralytics tracking mode](https://docs.ultralytics.com/modes/track/) for persistent IDs, tracker choices, and result fields.
- [x] Define detector, tracker, identity persistence, and video evaluation protocol.
- [x] Implement detection-to-track association, lifecycle, lost-track recovery,
      and trajectory visualization.
- [x] Test crossings, occlusions, camera motion, duplicate IDs, and re-entry.
- [x] Report ID switches, IDF1/HOTA (where supported), MOTA, and FPS (EXP-007).

### 10 — Visual odometry, SLAM, and 3D reconstruction
- [x] Define sensor assumptions, coordinate frames, calibration, and map outputs.
- [x] Implement feature extraction/matching, motion estimation, pose graph/map
      stages, and a reproducible dataset runner.
- [x] Test low texture, motion blur, scale ambiguity, loop closure, and drift.
- [x] Report trajectory error, reprojection error, map quality, and runtime (EXP-008).

> Projects 06–08 remain blocked in this environment: PyTorch/Ultralytics are not
> installed, no licensed labeled dataset is present, and no GPU (`nvidia-smi`)
> is available. Install PyTorch via the official selector and validate dataset
> licensing/splits before starting those milestones.

## Platform and learning portal follow-ups

- [x] Implement the loopback-only local image/video tool UI and API; complete
      full pytest/Ruff/security verification before treating the milestone as done.
- [ ] Configure a compatible local deblur and semantic-mask adapter before
      claiming those operations are available.
- [x] Implement Project 02's bounded orchestration harness and sample-check
      queue/retry/circuit recovery. Verify realistic load and record measured
      queue/recovery behavior before treating the milestone as done.
- [x] Implement Project 04's Python AI SDK parity, bounded tool loop, image/video
      tool calls, and approval-gated software factory. Verify with offline
      fixtures, measured harness load/recovery, and a real factory smoke run;
      record results in `docs/experiments.md` (EXP-004).
- [ ] Verify OpenCode Console API client against an authorized account and
      provider; free-tier chat models remain OpenCode-app-only for external callers.
      Live requests from this workstation were blocked by HTTP 403 (Cloudflare 1010).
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
