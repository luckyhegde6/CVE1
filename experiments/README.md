# Experiments

All experiment code lives here, separate from the reusable `src/cve1` package.
`src/cve1` stays a clean library; `experiments/` holds the throwaway scripts,
configs and notes for each question you ask of an image pipeline.

## Layout

```text
experiments/
  001_edge_threshold_sweep/
    run.py          # executable experiment
    config.yaml     # parameters, seed, input paths
    notes.md        # question, observations, conclusion
```

Number folders in the order they were run (`001_`, `002_`, ...). A single-file
experiment is fine when there is no config to tune.

## Conventions

- Reuse functions from `cve1` instead of copying processing code.
- Read inputs from `data/input/`; write artifacts to `outputs/<experiment-id>/`.
- Never commit datasets, model weights or generated outputs.
- Record the result in `docs/experiments.md` using its template fields.
- Keep experiments reproducible: pin parameters in `config.yaml`, set a seed,
  and note the Python/package versions and hardware in the notes.

## Running an experiment

```powershell
.\.venv\Scripts\Activate.ps1
python experiments/001_edge_threshold_sweep/run.py --config experiments/001_edge_threshold_sweep/config.yaml
```

`experiments/` is on the basedpyright path (`pyrightconfig.json`), so new code
gets the same type checking as `src/`.
