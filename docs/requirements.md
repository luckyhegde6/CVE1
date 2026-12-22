# Project Requirements

## Purpose
CVE1 is a learning-first Computer Vision engineering repository. Its first deliverable is an OpenCV image-processing playground that provides a safe and testable foundation for later projects.

## Environment
- OS: Windows 11.
- GPU: NVIDIA GeForce GTX 1650; exact VRAM, driver and system RAM are unverified.
- Python target: 3.13, subject to package compatibility verification.
- IDE: Visual Studio Code.
- Base libraries: NumPy, OpenCV and Pillow. PyTorch is installed separately using the official platform-specific selector.

## Functional requirements
- FR-01: Read an image from a user-supplied path.
- FR-02: Report width, height, channel count and data type.
- FR-03: Convert an image to grayscale.
- FR-04: Apply Gaussian blur with a validated odd kernel size.
- FR-05: Detect edges using Canny.
- FR-06: Apply binary thresholding.
- FR-07: Save results to an explicit output path.
- FR-08: Never overwrite the input implicitly.
- FR-09: Explain the mathematical basis of each operation.
- FR-10: Test normal and invalid inputs.

## Non-functional requirements
- Modular, typed and documented Python.
- Core operations work without a GPU.
- Dependencies are declared.
- Errors are actionable.
- Tests run on CPU.
- Raw datasets, model weights and generated outputs are excluded from Git by default.
- Starter application remains lightweight for the GTX 1650 system.

## Acceptance criteria
A clean environment installs the project; CLI operations work on valid images; invalid inputs fail clearly; unit tests and Ruff pass; setup and usage are documented.

## Out of scope
GUI, model training, pretrained model downloads, CUDA-enabled OpenCV, dataset annotation, real-time camera processing and model serving.
