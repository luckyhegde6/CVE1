<div align="center">

# CVE1 · Computer Vision Engineering Lab

**From pixels to perception — learn the theory, build the algorithms, validate the results, and engineer systems that ship.**

[![Python CI](https://github.com/luckyhegde6/CVE1/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/luckyhegde6/CVE1/actions/workflows/ci.yml)
[![Security Guardrails](https://github.com/luckyhegde6/CVE1/actions/workflows/security.yml/badge.svg?branch=main)](https://github.com/luckyhegde6/CVE1/actions/workflows/security.yml)
[![GitHub Pages](https://github.com/luckyhegde6/CVE1/actions/workflows/deploy-pages.yml/badge.svg?branch=main)](https://github.com/luckyhegde6/CVE1/actions/workflows/deploy-pages.yml)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-5C3EE8?logo=opencv&logoColor=white)](https://opencv.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-learning_track-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![License](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)

[**Open Learning Portal**](https://luckyhegde6.github.io/CVE1/) ·
[**Explore Visual Explainers**](https://luckyhegde6.github.io/CVE1/visual-explainers/) ·
[**Launch Image Playground**](https://luckyhegde6.github.io/CVE1/visual-explainers/image-processing-playground.html) ·
[**Read the Wiki Knowledge Base**](wiki-seed/Home.md)

</div>

---

<p align="center">
  <img src="docs/assets/diagrams/vision-pipeline.svg" alt="Computer vision pipeline from image input through processing and visual understanding" width="92%">
</p>

## What is CVE1?

CVE1 is a long-running, engineering-first Computer Vision laboratory. It is structured as a progressive curriculum and a practical project workspace—not a collection of disconnected notebooks.

The learning loop is deliberate:

**Understand the problem → derive the math → visualize the algorithm → implement it → test it → measure it → optimize it → deploy it.**

The scope grows from image representation and classical vision to deep learning, detection, segmentation, tracking, 3D vision, multimodal systems and production MLOps.

## Explore the lab

<table>
<tr>
<td width="50%" valign="top">

### <a href="https://luckyhegde6.github.io/CVE1/">Learning portal</a>

A guided entry point for the curriculum, labs, resources, visual explainers and experiment journal.

### <a href="https://luckyhegde6.github.io/CVE1/visual-explainers/">Visual textbook</a>

Interactive and illustrated lessons with diagrams, algorithm sequences, equations and worked examples.

### <a href="https://luckyhegde6.github.io/CVE1/visual-explainers/image-processing-playground.html">Image Processing Playground</a>

Upload a local image and experiment with OpenCV.js operations directly in the browser.

</td>
<td width="50%" valign="top">

### <a href="docs/learning_roadmap.md">Learning roadmap</a>

The staged path from fundamentals to advanced CV and deployment.

### <a href="docs/implementation_plan.md">Implementation plan</a>

Milestones, deliverables and engineering progression.

### <a href="wiki-seed/Home.md">Wiki knowledge base</a>

Topic-oriented notes, engineering standards, troubleshooting and session continuity.

</td>
</tr>
</table>

## Curriculum map

| Track | What you will learn |
|---|---|
| **01 · Image fundamentals** | Pixels, image arrays, color spaces, histograms, sampling and image quality |
| **02 · Image processing** | Filtering, convolution, thresholding, morphology, edges and enhancement |
| **03 · Classical vision** | Contours, features, matching, RANSAC, geometric transforms and camera calibration |
| **04 · Motion & geometry** | Optical flow, stereo vision, depth, visual odometry and registration |
| **05 · Deep learning** | Neural networks, CNNs, transfer learning, transformers and training workflows |
| **06 · Detection & segmentation** | YOLO, two-stage detectors, semantic/instance segmentation and evaluation |
| **07 · Video understanding** | Multi-object tracking, pose, OCR, action recognition and video analytics |
| **08 · 3D & advanced vision** | SLAM, point clouds, reconstruction, NeRFs, Gaussian Splatting and VLMs |
| **09 · Production engineering** | Profiling, quantization, ONNX, acceleration, APIs, Docker and monitoring |

### Latest visual lesson collection

- Histogram equalization and CLAHE
- Contours and connected components
- Camera calibration and lens distortion
- Optical flow and motion estimation
- Stereo vision and depth estimation
- CNN architecture comparison
- YOLO detection pipeline
- Semantic and instance segmentation
- Multi-object tracking
- SLAM and 3D reconstruction

Every advanced lesson has a Markdown technical note, a reusable SVG diagram and an illustrative CSV sample under `docs/`.

## Interactive Image Processing Playground

The browser playground uses OpenCV.js 4.13.0 with WebAssembly and includes:

- Grayscale conversion and HSV channel extraction
- Histogram equalization and CLAHE
- Gaussian and median smoothing
- Global and adaptive thresholding
- Canny edge detection and Sobel gradients
- Original/output comparison, intensity histogram and PNG export

**Privacy note:** image processing happens in the browser; the playground does not upload your image to a CVE1 backend. The browser runtime is CPU/WebAssembly-based and does not use CUDA. Use the Python/OpenCV implementation for local experiments and GPU-specific work.

## Quick start · Windows PowerShell

**Current development baseline:** Windows 11, NVIDIA GeForce GTX 1650, Python 3.13 and VS Code. Confirm the installed driver, available VRAM and Python environment on the target machine before choosing GPU training settings.

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python scripts/verify_environment.py
```

If PowerShell blocks activation in the current process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### PyTorch and CUDA

Install PyTorch separately using the current official selector. The CUDA version reported by `nvidia-smi` is the driver's supported CUDA level; it does not prove that the CUDA Toolkit is installed locally.

1. Run `nvidia-smi` and record driver and GPU memory.
2. Select Windows, Pip, Python and a compatible CUDA build at the [PyTorch installation selector](https://pytorch.org/get-started/locally/).
3. Run the generated command inside the activated virtual environment.
4. Verify with `python scripts/verify_environment.py --require-torch`.

A CPU-only PyTorch setup is a valid starting point. The core OpenCV curriculum does not require CUDA.

## First practical project

Start with the command-line image-processing tool:

```powershell
python -m cve1.cli info data/input/sample.jpg
python -m cve1.cli gray data/input/sample.jpg --output outputs/sample-gray.png
python -m cve1.cli blur data/input/sample.jpg --output outputs/sample-blur.png --kernel 5
python -m cve1.cli edges data/input/sample.jpg --output outputs/sample-edges.png
python -m cve1.cli threshold data/input/sample.jpg --output outputs/sample-threshold.png --value 127
```

Reproduce the Project 01 enhancement comparison with
`python scripts/generate_low_light_sample.py` and
`python scripts/evaluate_enhancement.py`; see
[Project 01](docs/projects/01_low_light_image_enhancement.md) and
[EXP-001](docs/experiments.md).

Run the Project 02 part inspector with
`python -m cve1.cli inspect <input> --output <annotated.png>`, or reproduce its
synthetic evidence with `python scripts/evaluate_inspection.py`; see
[Project 02](docs/projects/02_part_inspection.md) and EXP-002 in
[experiments](docs/experiments.md).

Reproduce the Project 03 calibration and rectification evidence with
`python scripts/evaluate_calibration.py`; see
[Project 03](docs/projects/03_document_scanner.md) and EXP-003 in
[experiments](docs/experiments.md).

Reproduce the Project 04 optical-flow evidence with
`python scripts/evaluate_motion.py`; see
[Project 04](docs/projects/04_optical_flow.md) and EXP-005 in
Reproduce the Project 05 stereo depth evidence with
`python scripts/evaluate_stereo.py`; see
[Project 05](docs/projects/05_stereo_depth.md) and EXP-006 in
[experiments](docs/experiments.md).

Reproduce the Project 09 tracking evidence with
`python scripts/evaluate_tracking.py`, and Project 10 visual odometry with
`python scripts/evaluate_vo.py`; see EXP-007 and EXP-008 in
[experiments](docs/experiments.md).

For the local image/video tool UI, run `python -m cve1.cli local-tools` and open
the loopback URL it prints. See [the local media tool and orchestration specs](docs/projects/03_local_media_tools.md)
for security boundaries, tool behavior, and the external-model adapter contract.

The Python AI SDK client, bounded tool loop, image/video tool calls, and
approval-gated software factory are available through `python -m cve1.cli loop`
and `python -m cve1.cli factory`; see [Project 04](docs/projects/04_ai_sdk_loop_factory.md)
and [OpenCode Console API usage](docs/opencode_console.md).

Run the quality checks:

```powershell
python -m pytest
python -m ruff check .
python scripts/validate_site.py
```

## Repository guide

| Location | Purpose |
|---|---|
| `src/cve1/` | Reusable Python package and image-processing functionality |
| `tests/` | Automated unit and regression tests |
| `scripts/` | Environment checks and validation utilities |
| `configs/` | Reproducible experiment configuration |
| `docs/` | Requirements, architecture, roadmap, decisions and technical lessons |
| `docs/assets/diagrams/` | Reusable SVG diagrams for lessons and documentation |
| `docs/assets/samples/` | Small illustrative CSV fixtures; not benchmark datasets |
| `site/` | Static GitHub Pages portal, explainers and browser playground |
| `wiki-seed/` | Wiki-ready Markdown knowledge base and navigation |
| `data/` | Local data workspace; raw inputs should remain unchanged |
| `outputs/` | Generated experiment outputs (not committed) |

## Wiki knowledge base

The Wiki content is maintained as Markdown in `wiki-seed/` so it can be reviewed and versioned with the source repository. The separate GitHub Wiki repository has not yet been initialized; these links intentionally target the available source pages rather than a broken Wiki URL.

- [Wiki home and navigation](wiki-seed/Home.md)
- [Learning roadmap](wiki-seed/Learning-Roadmap.md)
- [Getting started resources](wiki-seed/Getting-Started-Resources.md)
- [Environment setup](wiki-seed/Environment-Setup.md)
- [Computer Vision fundamentals](wiki-seed/CV-Fundamentals.md)
- [Classical Computer Vision](wiki-seed/Classical-Computer-Vision.md)
- [Deep Learning](wiki-seed/Deep-Learning.md)
- [Detection and segmentation](wiki-seed/Detection-and-Segmentation.md)
- [Video and advanced vision](wiki-seed/Video-and-Advanced-Vision.md)
- [Visual explainers catalogue](wiki-seed/Visual-Explainers.md)
- [Practical projects](wiki-seed/Practical-Projects.md)
- [Production and MLOps](wiki-seed/Production-and-MLOps.md)
- [Engineering standards](wiki-seed/Engineering-Standards.md)
- [Experiment notebook](wiki-seed/Experiment-Notebook.md)
- [Troubleshooting](wiki-seed/Troubleshooting.md)
- [Session handoff](wiki-seed/Session-Handoff.md)

## Engineering principles

- Preserve raw inputs; write generated artifacts to `outputs/`.
- Prefer small, reproducible experiments with recorded configuration and seeds.
- Measure task-specific accuracy, latency and memory instead of guessing.
- Keep optional GPU dependencies separate from the portable base environment.
- Never commit credentials, model weights, private datasets or local environment files.
- Treat illustrative samples as teaching fixtures, not empirical benchmark results.
- Never report a test, benchmark, training run or deployment as successful unless it was executed and verified.

## Documentation and references

- [Environment setup](docs/environment_setup.md)
- [Requirements](docs/requirements.md)
- [Architecture](docs/architecture.md)
- [Implementation plan](docs/implementation_plan.md)
- [Design decisions](docs/design_decisions.md)
- [Failure modes](docs/failure_modes.md)
- [Experiment notes](docs/experiments.md)
- [OpenCode Console API client](docs/opencode_console.md)
- [Resilient orchestration plan and spec](docs/projects/02_resilient_orchestration.md)
- [Local media tool UI plan and spec](docs/projects/03_local_media_tools.md)
- [AI SDK, tool loop, and software factory plan and spec](docs/projects/04_ai_sdk_loop_factory.md)
- [Part counting and shape inspection plan and spec](docs/projects/02_part_inspection.md)
- [Document scanner and measurement calibration plan and spec](docs/projects/03_document_scanner.md)
- [Motion analysis for traffic/video plan and spec](docs/projects/04_optical_flow.md)
- [Stereo depth and obstacle distance plan and spec](docs/projects/05_stereo_depth.md)
- [Multi-object tracking plan and spec](docs/projects/09_multi_object_tracking.md)
- [Visual odometry and sparse mapping plan and spec](docs/projects/10_visual_odometry_slam.md)
- [Official OpenCV documentation](https://docs.opencv.org/)
- [PyTorch documentation](https://pytorch.org/docs/stable/index.html)
- [Ultralytics documentation](https://docs.ultralytics.com/)

---

<div align="center">

**Learn deeply. Build carefully. Verify everything.**

[Learning Portal](https://luckyhegde6.github.io/CVE1/) ·
[Repository](https://github.com/luckyhegde6/CVE1) ·
[Issues](https://github.com/luckyhegde6/CVE1/issues) ·
[Wiki source](wiki-seed/Home.md)

</div>


## Practical implementation projects

The visual lessons are being extended into runnable, testable engineering projects. The first project is [Low-Light Image Enhancement](docs/projects/01_low_light_image_enhancement.md), which implements global histogram equalization and CLAHE on image luminance with a Python API, CLI, tests, architecture, pseudocode, evaluation protocol, and failure-mode analysis. Track the one-at-a-time implementation queue in [TODO.md](TODO.md).
