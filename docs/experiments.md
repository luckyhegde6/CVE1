# Experiment Log

Copy this template for each meaningful experiment.

## Experiment template
- **ID:**
- **Date:**
- **Question / objective:**
- **Dataset and version:**
- **Input dimensions / format:**
- **Algorithm / model:**
- **Parameters:**
- **Python and package versions:**
- **Hardware / driver:**
- **Runtime and memory:**
- **Metrics / observations:**
- **Failure modes:**
- **Conclusion:**
- **Next experiment:**

## Initial baseline
No image-processing or model benchmark has been run yet. Populate this section only after executing the code on the target workstation.

## EXP-004 — Python AI SDK parity, bounded tool loop, and software factory

- **ID:** EXP-004
- **Date:** 2026-12-25 (UTC tests recorded on 2026-12-24)
- **Question / objective:** Verify the new AI SDK-equivalent client, bounded tool
  loop, image/video tool calls, approval-gated factory, and the audit fixes to
  the existing media/orchestration code.
- **Dataset and version:** No external dataset. Small generated 32×48 synthetic
  PNG and 24×16 4-frame MP4 fixtures; `tests/fixtures/opencode_models.json` and
  protocol response samples in the test modules.
- **Input dimensions / format:** 32×48 PNG (generated), 24×16 MP4 (4 frames),
  12×8 and 20×30 synthetic test images.
- **Algorithm / model:** Catalog-driven HTTP routing (Chat Completions,
  Responses, Anthropic Messages, Gemini `generateContent`), JSON-Schema tool
  calls, `OrchestrationHarness` admission/circuit/retry, local OpenCV transforms.
- **Parameters:** Harness `max_workers=4`, `queue_capacity=8`,
  `circuit_failure_threshold=3`, `circuit_cooldown=0.2 s` for the load sample;
  factory spec with `process(gray)` then `resize(24×16, keep_aspect)`.
- **Python and package versions:** Python 3.14.4, OpenCV 5.1.0, NumPy 2.5.5,
  Pillow (installed in `.venv`); PyTorch not installed.
- **Hardware / driver:** Local Windows workstation, CPU only; no GPU run.
- **Runtime and memory:** Measured factory verification durations: `pytest`
  12360 ms, `ruff` 251 ms, `validate_site` 511 ms, `check_sensitive` 1304 ms.
  Load sample of 40 concurrent jobs completed in 0.017 s.
- **Metrics / observations:**
  - `python -m pytest -q`: **97 passed** in ~11 s.
  - `python -m ruff check .`: **All checks passed**.
  - `python scripts/validate_site.py`: **282 local references across 27 HTML pages**.
  - `python scripts/check_sensitive.py --all` and `--self-test`: passed.
  - `node --check site/assets/lesson.js` and `playground.js`: passed.
  - Factory smoke run `987ef4a286e6` on a generated PNG: status `ok`,
    two chained media steps, all four checks `exit=0`, derived outputs under
    `outputs/factory/media/987ef4a286e6/`; raw input unchanged.
  - Harness load sample (40 submitted jobs, 12 submitting threads): `accepted=40`,
    `succeeded=32`, `failed=8`, `retries=2`, `rejected=7`, `max_running=1`,
    `max_queued=12` (= workers + queue capacity); `flaky-read` circuit opened,
    `steady-cv` stayed closed.
  - Circuit recovery sample (`threshold=2`, `cooldown=0.05 s`): open after two
    transient failures, blocked during cooldown, `circuit_half_open` probe
    succeeded and closed the breaker.
- **Failure modes:** A failed half-open probe with a permanent error now reopens
  the circuit (previously left it half-open forever); retry stops once a circuit
  opens; authenticated redirects to non-`opencode.ai` hosts and loopback adapter
  redirects to non-loopback hosts are refused; video output is size-checked
  incrementally; numeric image options are bounded; media MIME is inferred from
  bytes rather than the uploaded filename.
- **Conclusion:** The offline implementation, verification pipeline, and audit
  fixes are reproducible and pass local checks.
- **Live API limitation:** No live OpenCode Console request succeeded from this
  workstation: `opencode.ai` returned HTTP 403 (Cloudflare 1010) to Python
  `urllib`. All protocol tests are fixture-based offline tests; no live model
  response, cost, or free-model availability is claimed here. Free-tier chat
  models remain OpenCode-app-only per the official documentation.
- **Next experiment:** Verify the Console AI SDK client against an authorized
  Console account/provider with a paid or connected model, then record real
  request IDs, measured latency, and `usage.cost`.
