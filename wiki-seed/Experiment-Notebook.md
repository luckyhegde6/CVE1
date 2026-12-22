# Experiment Notebook

Copy this template for each meaningful experiment.

```markdown
# EXP-YYYY-MM-DD-001 — Short title
## Objective and hypothesis
## Environment
- OS / Python:
- CPU / GPU / driver / RAM / VRAM:
- Package versions:
## Dataset
- Source, license, version:
- Split and leakage checks:
## Method
- Algorithm / model:
- Configuration and seed:
## Execution
- Exact command:
- Duration:
## Results
- Task metrics:
- Latency / throughput / memory:
- Qualitative observations:
## Failure modes and limitations
## Conclusion
## Next experiment
```

## Evidence rules
- Keep raw output, logs and config with the experiment.
- Distinguish training, validation and test metrics.
- State whether metrics are single-run or averaged.
- Do not compare results from different splits or hardware without qualification.
- Record failed and inconclusive experiments; they prevent repeated dead ends.