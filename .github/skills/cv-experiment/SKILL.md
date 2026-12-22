---
name: cv-experiment
description: Plan, run and record a reproducible Computer Vision experiment in CVE1. Use when adding a dataset, training or evaluating a model, or comparing image-processing parameters.
---

# Run a CV experiment

1. Define the question and the metric before touching data.
2. Put inputs in `data/input/` (never commit them); keep raw data unchanged.
3. Copy `configs/default.yaml` to `configs/<experiment>.yaml` and record the seed,
   parameters and dataset version.
4. Implement reusable logic in `src/cve1/`; wire it into the CLI only if a user needs it.
5. Write generated artifacts to `outputs/` (never commit them).
6. Add a test for any new non-trivial function under `tests/`.
7. Record the result in `docs/experiments.md`: date, config, metric, hardware and what
   changed.
8. Run `python -m pytest` and `python -m ruff check .` before committing.

Report honestly: a failed or inconclusive run is a result, not something to hide.
