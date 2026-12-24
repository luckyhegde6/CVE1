---
name: plan-change
description: Plan a non-trivial CVE1 change before implementation; include verifiable steps, a visual explainer, and decision trade-offs and impacts.
---

# Plan a change

1. State the goal, affected areas, assumptions, and unresolved behavior choices.
2. Read the relevant implementation, docs, tests, and repository instructions.
3. Write implementation steps as `change → how it is verified`.
4. Add a task-specific visual explainer under `docs/assets/diagrams/` (SVG
   preferred) and embed or link it from the plan/spec.
5. Record consequential decisions as **Decision → Trade-off → Impact** and
   mention materially different alternatives.
6. State acceptance criteria and deliberate exclusions.
7. Only then edit code, validate the exact behavior, and keep the tree green.

The diagram complements the plan; it does not replace written steps or tests.
