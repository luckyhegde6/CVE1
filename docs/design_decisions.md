# Design Decisions

## ADR-001 — Small Python package
**Status:** Accepted. Use a `src/` layout with reusable package and thin CLI. This separates processing logic from user interaction.

## ADR-002 — PyTorch is not a base dependency
**Status:** Accepted. Install via the official platform-specific selector after base environment verification. CPU/CUDA wheels differ and GPU driver compatibility matters.

## ADR-003 — Python 3.13 target
**Status:** Accepted. Use the user's selected version and validate actual package support. If a future dependency lacks a compatible wheel, isolate that experiment in a separate Python 3.12 environment.

## ADR-004 — CPU-first tests
**Status:** Accepted. Core image-processing tests do not require CUDA. GPU checks are optional environment diagnostics.

## ADR-005 — Preserve raw inputs
**Status:** Accepted. Processing returns derived arrays and CLI writes to an explicit output path to avoid accidental source-data loss.


## Decision: browser Image Processing Playground

**Status:** Proposed implementation, pending browser verification.

**Context:** GitHub Pages is static hosting and cannot execute the repository's Python OpenCV package. The playground must nevertheless perform real image operations without introducing a backend or uploading user images.

**Decision:** Use the OpenCV.js 4.13.0 build compiled to WebAssembly in the browser, pinned to a versioned official documentation URL. Keep the Python OpenCV package as the reference implementation for offline processing and automated tests.

**Consequences:**
- User-selected pixels are processed in the browser tab; no CVE1 image-processing API is called.
- First use requires downloading the OpenCV.js runtime from the official OpenCV documentation host.
- Browser processing is CPU/WebAssembly-based and does not use the local GTX 1650 CUDA runtime.
- Large images are downscaled to a bounded working dimension and uploads above 20 MB are rejected.
- The playground must release OpenCV Mat objects to avoid WebAssembly heap growth.
- Browser smoke tests must cover loading, every operation, histogram, reset, download, errors and mobile layout.

## ADR-006 — Bounded local orchestration and safe recovery

**Status:** Accepted.

- **Decision:** Use a small standard-library Python harness with bounded worker
  admission, observable task context/health, per-service circuit breakers, and
  opt-in retry for classified transient failures. Integrate OpenCode API calls
  without retrying POST requests.
- **Trade-off:** Single-process, in-memory coordination is less durable and less
  elastic than a distributed queue; conservative mutation semantics require
  manual recovery when a POST outcome is uncertain.
- **Impact:** Model/API and generic workflow callback loads have explicit
  backpressure and bounded recovery while avoiding duplicate generation jobs
  and charges. The harness exposes an adapter surface but does not claim access
  to private Copilot orchestration state.
- **Alternative considered:** External broker / auto-scaling orchestration was
  deferred because the repository has no distributed workload evidence or
  operational service boundary.

See [Project 02 — Resilient local orchestration](projects/02_resilient_orchestration.md)
and its [control-loop visual](assets/diagrams/resilient-orchestration-loop.svg).

## ADR-007 — Local media tools UI and model boundary

**Status:** Accepted.

- **Decision:** Serve the media UI and JSON API from one `127.0.0.1` Python
  process, authenticate browser tool calls with an ephemeral token, and keep
  OpenCode credentials server-side. Use OpenCV for deterministic transforms,
  OpenCode vision for tag/classification/date estimates, and a local adapter
  contract for true deblur/segmentation.
- **Trade-off:** The user must launch the local server; hosted vision calls
  disclose selected media to the provider, and true deblur/masks require a
  separately configured local model service.
- **Impact:** Local CV never needs network access, API keys do not enter public
  site JavaScript, and unsupported AI pixel operations fail explicitly rather
  than returning approximate results as if correct.
- **Alternative considered:** Public Pages-to-localhost CORS was rejected
  because cross-origin browser access to a local unauthenticated service is a
  security risk. Provider image editing was rejected as a substitute for
  verifiable deblur/segmentation output.

See [Project 03 — Local image and video tool UI](projects/03_local_media_tools.md)
and its [tool-flow visual](assets/diagrams/local-media-tool-flow.svg).

## ADR-008 — Python AI SDK parity, bounded tool loop, approval-gated factory

**Status:** Accepted.

- **Decision:** Mirror `@opencode/ai-sdk-provider` semantics (catalog-driven
  protocol routing, `x-opencode-session`, Console usage/cost fields, JSON-Schema
  tool calls across Chat Completions, Responses, Anthropic Messages and Gemini
  `generateContent`) in `src/cve1/ai_sdk.py`; run a bounded model/tool loop in
  `src/cve1/tool_loop.py` on `OrchestrationHarness`; expose required image and
  video tool calls in `src/cve1/media_tool_calls.py`; wrap them in an
  approval-gated factory in `src/cve1/software_factory.py` that only runs an
  allowlist of local checks and writes reports under `outputs/factory/`.
- **Trade-off:** No TypeScript SDK, streaming SSE, Go subscription sessions,
  or autonomous code edits; protocol changes must be tracked in Python and a
  human must approve and commit factory outcomes.
- **Impact:** One Python runtime for CV, orchestration, and verification; zero
  new dependencies; explicit cost consent (`allow_paid`); free-tier chat models
  are detected and rejected with `opencode run` guidance; prompts, media bytes
  and credentials never enter harness events or factory reports.
- **Alternatives considered:** Adding a Node/TypeScript package for
  `@opencode/ai-sdk-provider` and calling local Python tools over loopback HTTP
  would add a build toolchain and a second security boundary without CV benefit.
  An autonomous self-editing factory was rejected in favor of a deterministic
  plan plus measured verification and human review.

See [Project 04 — AI SDK, bounded loop, and software factory](projects/04_ai_sdk_loop_factory.md)
and its [visual explainer](assets/diagrams/ai-sdk-loop-factory.svg).

## ADR-009 — Connected-component part counting with filled external contours

**Status:** Accepted.

- **Decision:** In `src/cve1/inspection.py`, threshold and apply small
  morphological open/close, fill `RETR_EXTERNAL` contours, then label
  8-connected components and classify shape using circularity, solidity, and
  bounding-box extent.
- **Trade-off:** Holes are ignored and touching parts merge; no watershed
  splitting or real-camera illumination normalization.
- **Impact:** Deterministic, dependency-free counting with measurable precision
  and recall on a seeded synthetic scene; documented limits prevent overstating
  real-line readiness.
- **Alternatives:** `RETR_CCOMP` hole counting was rejected because holes would
  inflate part counts; watershed splitting was deferred until touching-part
  ground truth exists.

See [Project 02 — Part counting and shape inspection](projects/02_part_inspection.md)
and its [pipeline visual](assets/diagrams/part-inspection-pipeline.svg).

## ADR-010 — Declared square-unit calibration contract

**Status:** Accepted.

- **Decision:** Require `square_size` and `square_unit` on every calibration
  request; report rectified distances in the caller's declared unit and never
  infer physical scale from pixels.
- **Trade-off:** A mislabelled square size causes proportionally wrong metric
  distances that cannot be detected from reprojection error alone.
- **Impact:** Intrinsics remain invariant to unit scale while extrinsics and
  measured distances scale linearly, making unit errors traceable to capture
  metadata.
- **Alternatives:** Defaulting to millimetres or metres was rejected because a
  hidden default silently produces 10×–100× measurement errors.

See [Project 03 — Document scanner and measurement calibration](projects/03_document_scanner.md)
and its [visual explainer](assets/diagrams/calibration-rectification.svg).

## ADR-011 — Sparse plus dense flow with explicit coverage

**Status:** Accepted.

- **Decision:** Compute Lucas–Kanade feature tracks and Farneback dense flow
  separately, report active track counts and magnitude statistics, and draw
  vector overlays without fabricating missing tracks.
- **Trade-off:** Two algorithms per frame pair use more CPU than one method.
- **Impact:** Low texture, occlusion, and blur become measurable track loss
  instead of confident but wrong vectors; dense flow covers textureless areas
  with an explicit smoothness prior.
- **Alternatives:** Deep optical flow networks were excluded to preserve
  CPU-only base dependencies and offline reproducibility.

See [Project 04 — Motion analysis for traffic/video](projects/04_optical_flow.md)
and its [visual explainer](assets/diagrams/optical-flow-analysis.svg).
## ADR-012 — Invalid-aware stereo depth

**Status:** Accepted.

- **Decision:** Convert StereoSGBM disparity to metres using a caller-declared
  baseline and focal length, mark low-confidence or out-of-range disparity as
  `NaN` with a validity mask, and report drift from rectified feature matches.
- **Trade-off:** Textureless, saturated, and occluded regions contain holes;
  disparity discontinuities can still produce outlier matches.
- **Impact:** No invented obstacle distances, and evaluation reports both
  interior accuracy and boundary/outlier error honestly.
- **Alternatives:** Filling invalid pixels with a constant or median depth was
  rejected because it hides occlusion and reflective-surface failures.

See [Project 05 — Stereo depth and obstacle distance](projects/05_stereo_depth.md)
and its [visual explainer](assets/diagrams/stereo-depth-flow.svg).

## ADR-013 — Deterministic IoU association with explicit identity lifecycle

**Status:** Accepted.

- **Decision:** Associate caller-supplied detections to active/lost tracks with
  deterministic greedy IoU matching and optional constant-velocity prediction;
  retain IDs through short occlusion (`max_age`) and report MOTA, IDF1, and
  HOTA.
- **Trade-off:** Crossing objects with similar appearance can swap IDs; no
  Re-ID embeddings or global Hungarian assignment.
- **Impact:** Reproducible CPU-only tracking with honest ID-switch reporting;
  heavy-occlusion/crowd cases are documented failures rather than hidden.
- **Alternatives:** Deep SORT with Re-ID weights was deferred because it needs
  model weights and a licensed re-identification dataset.

See [Project 09 — Multi-object tracking](projects/09_multi_object_tracking.md)
and its [visual explainer](assets/diagrams/multi-object-tracking.svg).

## ADR-014 — Unit-scale monocular VO with explicit scale ambiguity

**Status:** Accepted.

- **Decision:** Chain ORB + RANSAC essential-matrix poses at unit scale unless
  the caller declares a metric `scale`, triangulate a capped sparse map, and
  report similarity-aligned trajectory error alongside the fitted scale factor.
- **Trade-off:** No bundle adjustment, IMU, or dense reconstruction; drift
  accumulates on long paths.
- **Impact:** Honest monocular geometry with visible scale factor and drift;
  metric claims require declared scale or external calibration.
- **Alternatives:** Factor-graph SLAM libraries (g2o/GTSAM) were deferred due
  to native dependencies and lack of physical-camera calibration evidence.

See [Project 10 — Visual odometry and sparse mapping](projects/10_visual_odometry_slam.md)
and its [visual explainer](assets/diagrams/visual-odometry-flow.svg).
