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
