# Project 04 — Python AI SDK, bounded tool loop, and software factory

> Status: implemented and verified offline (EXP-004); live Console API pending
> Runtime: Python standard library + existing OpenCV/Pillow dependencies
> Boundary: opt-in model calls, bounded local execution, no autonomous repo edits

![AI SDK loop and software factory](../assets/diagrams/ai-sdk-loop-factory.svg)

## Goal

Bring the documented OpenCode Console [AI SDK provider](https://opencode.ai/docs/console/api/ai-sdk/)
semantics into the CVE1 Python package: catalog-driven model routing, usage/cost
metadata, connected-provider routes, and protocol-neutral tool definitions. Wrap
that client in a bounded tool-calling loop on top of `OrchestrationHarness`, expose
the required image and video processing tool calls, and surround them with a
bounded, approval-gated software factory that verifies real results.

Documentation sources consulted: [free models](https://opencode.ai/docs/console/models/#free-models),
[Providers API](https://opencode.ai/docs/console/api/providers/),
[Images API](https://opencode.ai/docs/console/api/images/),
[Videos API](https://opencode.ai/docs/console/api/videos/),
[Inference API](https://opencode.ai/docs/console/api/inference/),
[Harnesses](https://opencode.ai/docs/console/harnesses/), and
[AI SDK provider](https://opencode.ai/docs/console/api/ai-sdk/).

## Assumptions

- `@opencode/ai-sdk-provider` is a TypeScript package; CVE1 remains a Python
  package and mirrors its observable behavior over the documented HTTP APIs
  instead of adding a Node build step.
- Free-tier chat models remain unavailable to external clients (HTTP 403); the
  client must detect them from live catalog cost metadata and explain the
  `opencode run -m opencode/<model-id>` path rather than pretending to call them.
- Paid, Go, and connected-provider (`custom/conn_...`) models are allowed only
  with explicit `allow_paid` confirmation; confirmation is not a budget cap.
- Media and prompts sent to hosted providers follow the privacy limits recorded
  in `docs/opencode_console.md`. Deterministic CV stays on the workstation.

## Plan and verification

Each step is verified with offline tests that never make network calls, plus the
repository's standard checks.

1. **AI SDK-equivalent client (`src/cve1/ai_sdk.py`)** → Add `ToolSpec`,
   `ToolCall`, `Usage`, and `ModelResponse`; translate JSON-Schema tools and tool
   results across the four documented text protocols (Chat Completions,
   Responses, Anthropic Messages, Gemini `generateContent`); send
   `x-opencode-session` for conversation consistency; extract Console billing
   fields (`usage.cost`, `usage.opencode`, `usageMetadata`) as `Usage`. Verify
   with fixture-based tests for all four protocols, session header, usage,
   connected-provider routing, and free-model rejection.
2. **Bounded tool loop (`src/cve1/tool_loop.py`)** → Run at most `max_steps`
   turns, dispatch tool calls through `TaskContext` parent lineage on
   `OrchestrationHarness`, treat unknown/failing tools as structured error
   results, and return an explicit `stop_reason`. Verify bounded steps, tool
   dispatch, error handling, lineage, and non-replay of POST calls.
3. **Required image/video tool calls (`src/cve1/media_tool_calls.py`)** →
   Register JSON-Schema tools for local transforms (`process`, `enhance`,
   `resize`, `convert`, `deblur`, `mask`), hosted analysis (`tagify`,
   `classify`, `extract-date`), video frame analysis, image generation, video
   generation, and health inspection. Reuse `execute_media_tool` and
   `OpenCodeClient` so byte/dimension/duration limits, output confinement, and
   no-overwrite rules are shared. Verify with real small generated fixtures and
   mocked hosted responses.
4. **Bounded software factory (`src/cve1/software_factory.py`)** → Implement
   `spec → plan → approve → run → verify → record`. Verification invokes an
   allowlist of local checks (`pytest`, `ruff`, `validate_site.py`,
   `check_sensitive.py --all`) with bounded timeout and captured exit codes.
   Reports go to `outputs/factory/` only; no autonomous source edits. Verify
   approval gate, measured check reporting, bounded output, and failure handling.
5. **CLI, docs, and full verification** → Add `loop` and `factory` CLI commands,
   document the contracts and decisions, add the visual explainer, record actual
   test/ruff/guard results in `docs/experiments.md`, and update `TODO.md`. Run
   `pytest`, `ruff check .`, `validate_site.py`, `check_sensitive.py --all`, and
   Node syntax checks.

## Acceptance criteria

- Tool schemas and tool results round-trip on all four supported text protocols.
- Session ID header and Console usage/cost fields are preserved without storing
  prompts, media bytes, or API keys in harness events.
- The loop cannot exceed `max_steps`; tool execution errors are reported as
  structured tool results and never trigger retry of non-idempotent POST calls.
- Image/video tool calls reuse existing limits and keep generated outputs under
  `outputs/`; raw inputs are never modified.
- Hosted analysis and generation require explicit `allow_paid`; free-tier chat
  models are rejected with actionable guidance.
- The factory does nothing beyond planning until approved, never edits tracked
  source files, and reports exact exit codes of the checks it actually ran.

## Decisions — trade-off — impact

### Python HTTP parity instead of the TypeScript AI SDK package

- **Decision:** Mirror `@opencode/ai-sdk-provider` routing, usage, and tool
  semantics in `src/cve1/ai_sdk.py` over the documented HTTP endpoints.
- **Trade-off:** No TypeScript type-safe SDK, streaming SSE, or provider package
  updates; the Python client must follow catalog protocol changes.
- **Impact:** Zero new runtime dependencies, CPU-only offline tests, and one
  language across the CV package, harness, and factory.
- **Alternatives:** Adding `package.json` with `@opencode/ai-sdk-provider` and
  calling local Python tools over loopback HTTP would introduce a Node build and
  a second security boundary for no CV benefit in this milestone.

### Bounded tool loop on the existing harness

- **Decision:** Use `OrchestrationHarness` as the admission/circuit/retry
  boundary for both model calls and tool execution, with `TaskContext` lineage.
- **Trade-off:** Single-process, in-memory coordination; no durable task queue.
- **Impact:** Predictable resource usage and health events without prompt or
  payload logging; non-idempotent POST calls are never replayed.

### Approval-gated factory with no autonomous repo edits

- **Decision:** The factory plans deterministic tool steps, executes only after
  explicit approval, writes derived artifacts under `outputs/factory/`, and runs
  only an allowlist of verification commands.
- **Trade-off:** A human must approve and commit changes; the factory does not
  self-modify the codebase.
- **Impact:** Faster repeatable CV workflows with measurable checks while
  preserving the repository's safety and review rules.

## Recorded verification

See [EXP-004](../experiments.md) for exact measured results: 97 offline tests
passed, Ruff/site/sensitive checks passed, a real factory smoke run on a
generated PNG produced two chained derived outputs with all four checks at
`exit=0`, and harness load/recovery samples stayed within configured bounds.
No live Console API call succeeded from this workstation (HTTP 403), so no live
cost or availability claim is made.

## Deliberately out of scope

- Streaming SSE for images, speech, or transcripts; Go subscription sessions;
  decision and embedding model methods.
- Retry of generation POST requests, file deletion, or overwriting existing
  generated media.
- Distributed orchestration, durable queues, browser automation, or autonomous
  code generation and commits.
