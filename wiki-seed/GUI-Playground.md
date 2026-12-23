# Desktop GUI Playground

A Tkinter desktop application for exploring the image-processing operations without writing code. It lives in `src/cve1/gui.py` and reuses the same functions as the command-line interface and the tests.

## Why a GUI

The CLI is fast for single operations, but learning vision benefits from a tight feedback loop: change a threshold, see the result immediately, change it again. The GUI keeps that loop visual while the underlying `cve1.processing` functions stay pure and tested.

## Launch

```powershell
.\.venv\Scripts\Activate.ps1
cve1-gui
# or, without the entry point:
python -m cve1.gui
```

The window offers:

- **Open image...** and **Save result...** for PNG, JPEG, BMP and TIFF files.
- An **Operation** selector: grayscale, Gaussian blur, Canny edges, binary threshold, histogram equalization and CLAHE.
- **Parameters** controls for the selected operation (kernel size, edge thresholds, threshold value, clip limit).
- A live preview canvas and a status line.

The preview is scaled to fit the canvas; saving always writes the full-resolution processed image.

## Walkthrough

### 1. Load an image

![Grayscale preview of the sample image](https://raw.githubusercontent.com/luckyhegde6/CVE1/main/assets/wiki/gui-01-grayscale.png)

Open a file and the default grayscale operation renders immediately.

### 2. Tune the operation

![Gaussian blur with kernel 9](https://raw.githubusercontent.com/luckyhegde6/CVE1/main/assets/wiki/gui-02-blur.png)

Each operation exposes only its own parameters; the preview refreshes as you change them.

### 3. Inspect edges

![Canny edges with low 80 and high 160](https://raw.githubusercontent.com/luckyhegde6/CVE1/main/assets/wiki/gui-03-edges.png)

Invalid combinations (for example a low threshold above the high one) are reported in the status line instead of crashing.

### 4. Save the result

![Saved output path in the status line](https://raw.githubusercontent.com/luckyhegde6/CVE1/main/assets/wiki/gui-04-saved.png)

The processed image is written to the chosen path, and the status line reports it.

## How the screenshots are made

The screenshots are reproducible, not hand-cropped:

```powershell
python scripts/capture_gui_screenshots.py data/input/sample.jpg
```

The script (Windows only) opens the real window, captures it with Pillow's `ImageGrab`, and writes `assets/wiki/gui-*.png`. It also writes `outputs/sample-edges.png` for the final state. Because it drives the actual widget code, it doubles as a visual smoke test of the GUI.

## Code map

| File | Role |
|---|---|
| `src/cve1/gui.py` | Tkinter widgets and event handlers |
| `src/cve1/playground.py` | Operation registry, parameter metadata and conversions (no Tkinter) |
| `tests/test_playground.py` | Unit tests for the registry and conversions |
| `tests/test_gui.py` | Widget smoke tests, skipped without tkinter or a display |
| `scripts/capture_gui_screenshots.py` | Regenerates the images on this page |

## Related

- [Practical Projects](Practical-Projects)
- [Experiment Notebook](Experiment-Notebook)
- [Engineering Standards](Engineering-Standards)
