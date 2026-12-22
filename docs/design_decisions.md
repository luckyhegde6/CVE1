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
