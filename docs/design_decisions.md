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
