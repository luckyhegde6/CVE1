# CVE1 — Computer Vision Engineering Lab

A practical, documented learning and engineering workspace for building Computer Vision systems from first principles through production deployment.

**Starting environment:** Windows 11, NVIDIA GeForce GTX 1650, Python 3.13, VS Code. GPU memory and driver details must be verified on the actual machine before selecting a training configuration.

## Goals

- Learn image representation, image processing and classical Computer Vision.
- Build a reliable foundation with Python, NumPy and OpenCV.
- Progress to PyTorch, classification, detection, segmentation and video analytics.
- Learn evaluation, optimization, testing, reproducibility and deployment.
- Maintain portfolio-quality projects with clear technical documentation.

## Repository map

| Path | Purpose |
|---|---|
| `docs/` | Requirements, architecture, setup, roadmap, visual lesson notes and experiment records |
| `docs/assets/` | Reusable SVG diagrams and small numeric teaching samples |
| `src/cve1/` | Reusable starter package |
| `scripts/` | Environment and hardware verification utilities |
| `tests/` | Automated tests |
| `configs/` | Experiment configuration templates |
| `data/input/` | Local input images (not committed) |
| `outputs/` | Generated results (not committed) |
| `assets/` | Repository-level images and diagrams |
| `site/` | Static GitHub Pages learning portal and visual explainers |
| `wiki-seed/` | Source Markdown for the GitHub Wiki |

## Quick start — Windows PowerShell

From the repository root:

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

If script activation is blocked in the current PowerShell process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Verify the base environment:

```powershell
python scripts/verify_environment.py
```

### Install PyTorch separately

PyTorch's CUDA wheel selection changes over time. Do not assume that the CUDA version printed by `nvidia-smi` is the locally installed CUDA Toolkit version, or that a particular wheel is always the right one.

1. Run `nvidia-smi` and record the driver and GPU memory.
2. Open the official [PyTorch Start Locally selector](https://pytorch.org/get-started/locally/).
3. Select Windows, Pip, Python and a CUDA build supported by the current driver and GTX 1650.
4. Run the generated command inside the activated `.venv`.
5. Verify with `python scripts/verify_environment.py --require-torch`.

A CPU-only PyTorch installation is an acceptable temporary fallback. OpenCV fundamentals do not require CUDA.

## First project: OpenCV Image Processing Playground

The first milestone is a small command-line image-processing tool. It supports image inspection, grayscale conversion, Gaussian blur, Canny edges and binary thresholding.

```powershell
python -m cve1.cli info data/input/sample.jpg
python -m cve1.cli gray data/input/sample.jpg --output outputs/sample-gray.png
python -m cve1.cli blur data/input/sample.jpg --output outputs/sample-blur.png --kernel 5
python -m cve1.cli edges data/input/sample.jpg --output outputs/sample-edges.png
python -m cve1.cli threshold data/input/sample.jpg --output outputs/sample-threshold.png --value 127
```

Run tests and lint checks:

```powershell
python -m pytest
python -m ruff check .
```

## Learning sequence

1. Image fundamentals and NumPy.
2. Color spaces, filtering, thresholding and edges.
3. Contours, morphology, geometric transforms and feature matching.
4. Camera calibration, optical flow and tracking.
5. Machine learning and PyTorch fundamentals.
6. CNN classification and transfer learning.
7. Object detection and segmentation.
8. Video analytics and deployment optimization.

See [docs/learning_roadmap.md](docs/learning_roadmap.md) and [docs/implementation_plan.md](docs/implementation_plan.md).

## Learning portal and resources

- **[CVExp1 Learning Portal](https://luckyhegde6.github.io/CVE1/)** — public roadmap, labs and experiment journal.
- **[Getting-started resources](https://luckyhegde6.github.io/CVE1/resources.html)** — includes the Ultralytics Episode 70 project walkthrough and official OpenCV/PyTorch references.
- **[Visual explainers](https://luckyhegde6.github.io/CVE1/visual-explainers/)** — foundational and advanced lessons spanning histogram enhancement, shape analysis, calibration, optical flow, stereo, CNN architectures, YOLO, segmentation, tracking and SLAM.
- **[Image Processing Playground](https://luckyhegde6.github.io/CVE1/visual-explainers/image-processing-playground.html)** — upload an image and run OpenCV.js/WebAssembly operations locally in your browser.
- **[GitHub Wiki](https://github.com/luckyhegde6/CVE1/wiki)** — detailed topic notes and engineering playbooks.
- **Wiki source seed:** [wiki-seed/](wiki-seed/) contains the initial Markdown pages and publishing instructions.

## Engineering principles

- Keep raw inputs unchanged; write generated artifacts to `outputs/`.
- Use small, reproducible experiments and record configurations and results.
- Measure accuracy, latency and memory instead of guessing.
- Keep optional GPU dependencies separate from the portable base environment.
- Do not commit datasets, model weights, credentials, virtual environments or generated outputs.
- Never report a test, training run or deployment as successful unless it was actually executed and verified.

## Documentation

Start with [docs/environment_setup.md](docs/environment_setup.md), then read [docs/requirements.md](docs/requirements.md) and [docs/architecture.md](docs/architecture.md).

## Current status

Repository bootstrap, the OpenCV CLI, an expanded visual curriculum and the browser-based Image Processing Playground are in place. The latest playground and lesson changes are under review in a feature branch. Python CI and security guardrails pass on GitHub, and the learning portal is deployed to GitHub Pages. Wiki source pages are maintained under `wiki-seed/`; the separate GitHub Wiki repository still needs initialization before those pages can be published. Local Windows/GPU setup is still to be verified on the target machine.
