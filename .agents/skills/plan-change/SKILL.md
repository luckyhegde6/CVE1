---
name: plan-change
description: Plan a non-trivial change in CVE1 before editing. Use when a request touches multiple files, changes behavior, or is ambiguous.
---

# Plan a change

1. Restate the goal in one sentence and list the files or areas it reaches.
2. Read the relevant code, docs and tests; name assumptions out loud.
3. If the request is ambiguous, ask before implementing.
4. Write the plan as `step → how it is verified` (test, command or manual check).
5. Add a task-specific visual explainer under `docs/assets/diagrams/` and
   embed/link it from the plan or spec.
6. Record consequential decisions as **Decision → Trade-off → Impact**,
   including relevant alternatives.
7. Pick the smallest complete change; list what you deliberately skip.
8. Only then edit, one step at a time, keeping the tree green.
