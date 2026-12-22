---
applyTo: "**/*.py"
---
# Python rules

- Python 3.10+; type hints on public functions; short, useful docstrings.
- Keep processing pure in `src/cve1/processing.py`, IO in `image_io.py`, and argument
  parsing in `cli.py`.
- Never modify input images in place.
- New non-trivial logic needs a test in `tests/`.
- Respect ruff: line length 88, rules E, F, I, B, UP.
