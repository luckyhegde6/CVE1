# Architecture

## Style
A small Python package with a thin command-line interface. Processing functions are reusable from a future notebook, GUI or API.

## Component view
```text
User / PowerShell or local browser UI
       |
       v
 cve1.cli (arguments and validation)
       |
       +----> cve1.image_io (read / write / metadata)
       |
       +----> cve1.processing (image operations)
       |
       +----> cve1.opencode (optional hosted Console APIs)
       |
       +----> cve1.orchestration (bounded queue, retry, circuit, health)
       |
       +----> cve1.local_api (loopback UI and typed media tool calls)
       |
       v
 outputs/ (derived images)

tests/ ----> package functions
scripts/ --> environment diagnostics
docs/ -----> design and learning records
```

## Responsibilities
- `image_io.py`: load, validate and save images.
- `processing.py`: grayscale, Gaussian blur, Canny and binary threshold.
- `cli.py`: parse commands and report results.
- `opencode.py`: optional OpenCode model discovery, inference, and media APIs.
- `orchestration.py`: bounded in-process task scheduling and recovery controls.
- `local_api.py`: authenticated loopback-only browser tool API.
- `media_tools.py`: local image/video transforms and analysis dispatch.
- `scripts/verify_environment.py`: inspect Python, OpenCV, NumPy and optional PyTorch/CUDA.
- `tests/`: CPU-only automated tests.

## Data flow
1. User supplies input path and operation.
2. CLI parses operation-specific parameters.
3. Image I/O loads a NumPy image array.
4. Processing returns a derived array.
5. Image I/O writes to the explicit output path.
6. CLI reports the destination.

Input images are not modified in place.

OpenCode operations run locally but call hosted APIs. Credentials are read from
`OPENCODE_API_KEY`; generated media is stored under `outputs/`. Video analysis
samples bounded JPEG frames locally. See [OpenCode Console API usage](opencode_console.md)
for cost, free-tier, and media privacy constraints.

The local media UI is served from `127.0.0.1` with a per-run random token.
Deterministic transforms run locally; AI analysis sends selected media to
OpenCode; true deblur and semantic-mask operations require an explicit local
model adapter. See [Project 03](projects/03_local_media_tools.md).

Launch the browser interface with `python -m cve1.cli local-tools`. The UI page
is package data served from the same loopback API origin; it is not wired to
public GitHub Pages.

## Dependency boundaries
Base dependencies are CPU-portable. PyTorch is deliberately separate because CPU and CUDA wheels differ and the GTX 1650's available memory and driver compatibility must be checked.

## Evolution
Add datasets, models, training, inference and evaluation modules only when a concrete milestone needs them. Avoid premature abstractions and empty directories.
