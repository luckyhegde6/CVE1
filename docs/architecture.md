# Architecture

## Style
A small Python package with a thin command-line interface. Processing functions are reusable from a future notebook, GUI or API.

## Component view
```text
User / PowerShell
       |
       v
 cve1.cli (arguments and validation)
       |
       +----> cve1.image_io (read / write / metadata)
       |
       +----> cve1.processing (image operations)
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
- `playground.py`: operation registry and Tkinter-free conversion helpers.
- `gui.py`: Tkinter desktop playground built on `playground.py` and `processing.py`.
- `scripts/verify_environment.py`: inspect Python, OpenCV, NumPy and optional PyTorch/CUDA.
- `tests/`: CPU-only automated tests.
- `experiments/`: per-question experiment code kept out of the reusable package.

## Data flow
1. User supplies input path and operation.
2. CLI parses operation-specific parameters.
3. Image I/O loads a NumPy image array.
4. Processing returns a derived array.
5. Image I/O writes to the explicit output path.
6. CLI reports the destination.

Input images are not modified in place.

## Dependency boundaries
Base dependencies are CPU-portable. PyTorch is deliberately separate because CPU and CUDA wheels differ and the GTX 1650's available memory and driver compatibility must be checked.

## Evolution
Add datasets, models, training, inference and evaluation modules only when a concrete milestone needs them. Avoid premature abstractions and empty directories.
