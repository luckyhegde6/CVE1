# Project 02 — Resilient local orchestration

> Status: implementation in progress
> Scope: OpenCode HTTP operations and generic local agent/workflow callbacks
> Runtime: Python standard library; hosted providers remain external

![Control-loop explainer](../assets/diagrams/resilient-orchestration-loop.svg)

## Goal

Provide an opt-in local orchestration harness that observes its own bounded
queue and execution health, applies explicit backpressure, recovers from
transient failures where replay is safe, and exposes task context without
recording prompts or credentials.

The harness can coordinate CVE1 model API operations and arbitrary local
workflow callbacks. It cannot inspect or control Copilot's private agent
runtime; integrations with an external orchestrator require an explicit adapter.

## Plan and verification

1. **Specify shared control-loop behavior** → Keep policy in a small typed Python
   module; use a bounded `ThreadPoolExecutor` admission budget, per-service
   circuit state, bounded retry/backoff, a health snapshot, and context/event
   records. Verify with deterministic unit tests using controlled callbacks.
2. **Connect OpenCode HTTP calls** → Route requests through the harness only
   when configured. Retry only safe GET operations; never automatically replay
   model generation, image creation, video creation, or other POST requests.
   Verify mocked transient GET recovery and a single attempt for POST.
3. **Demonstrate workflow orchestration** → Use the same API for generic
   idempotent/non-idempotent workflow callbacks with task and parent IDs. Verify
   bounded admission, overload rejection, circuit open/half-open recovery,
   events, and metrics under concurrent sample jobs.
4. **Document and verify operations** → Add CLI/API examples, failure modes,
   privacy boundaries, and this visual explainer. Run pytest, Ruff, sensitive
   content checks, and static-site validation; inspect the staged diff before
   commit.

## Control loop

`observe → classify → decide → act → verify`:

- **Observe:** maintain bounded counters for accepted/running/succeeded/failed
  work, retries, rejections, queue occupancy, per-service circuit state, and
  recent lifecycle events.
- **Classify:** separate transient transport/server failures from permanent
  errors. A caller must opt into retry for idempotent operations.
- **Decide:** reject when the bounded admission budget is full; deny requests
  to an open circuit until its cooldown; allow only one half-open probe.
- **Act:** apply bounded exponential backoff, execute at most the retry budget,
  or reject early with an actionable error.
- **Verify:** success resets a service breaker; a failed probe reopens it.
  Counters/events describe outcomes without storing request bodies.

## Decisions — trade-off — impact

### Local standard-library controller

- **Decision:** use a reusable Python harness, not an external queue/broker or
  orchestration dependency.
- **Trade-off:** a single process has bounded capacity and in-memory health
  history; it does not coordinate multiple machines or survive a restart.
- **Impact:** zero new runtime dependencies, straightforward CPU-only tests, and
  an adapter boundary for future distributed systems.

### Conservative retry semantics

- **Decision:** retries are opt-in and only happen for classified transient
  failures. OpenCode integration marks catalog/status/download GET requests safe;
  POST calls are never replayed automatically.
- **Trade-off:** some transient POST failures require user/operator inspection
  rather than automatic recovery.
- **Impact:** avoids duplicate generation charges, duplicate jobs, and unsafe
  side effects while still healing safe reads.

### Explicit health context, no inferred agent introspection

- **Decision:** task IDs, parent IDs, service labels, lifecycle events, and
  counters are caller-supplied/locally measured; no prompt, media bytes, key,
  environment dump, or private agent state is collected.
- **Trade-off:** debugging lacks payload-level replay and the system cannot
  introspect an agent runtime it does not own.
- **Impact:** observable local behavior with a smaller privacy/security surface;
  third-party agent systems connect through explicit adapters.

### Static concurrency with bounded admission

- **Decision:** configure a fixed worker count and bounded pending capacity;
  reject excess work after a configurable admission wait.
- **Trade-off:** capacity does not auto-scale and can leave idle slots during
  low-load periods.
- **Impact:** predictable resource usage and explicit overload signals instead
  of unbounded memory growth. Adaptive concurrency can be reconsidered after
  measured workload evidence.

## Acceptance criteria

- Queue capacity and worker count are bounded; saturation is visible and
  results in `OverloadedError`.
- Circuit states are observable; an open circuit blocks work until cooldown,
  permits one probe, and closes only after probe success.
- Retry attempts and delay are bounded and observable. A callback is not retried
  unless the caller declared it safe and the error is classified transient.
- Task context is available to health/events; telemetry has a bounded size and
  excludes prompts, secrets, image bytes, and arbitrary payloads.
- OpenCode POST requests are not replayed by the harness.
- Multiple concurrent callback jobs do not exceed configured worker/queue
  limits; closing the harness rejects new work and drains/shuts workers down.
- No new runtime dependencies; tests use representative local samples and never
  make network calls.

## Deliberately out of scope

- Remote/distributed orchestration, durable task queues, automatic scaling, or
  cloud deployment.
- Accessing or modifying private Copilot/agent runtime state.
- Autonomous code edits, credential refresh, spending limits, model selection,
  or retry of non-idempotent mutations.
- Persisting prompts, media, task payloads, or health events to disk.
