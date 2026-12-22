# Implementation Plan

## Milestone 0 — Repository bootstrap
- [x] Add requirements, architecture, setup and roadmap documentation.
- [x] Add a minimal reusable OpenCV package and CLI.
- [x] Add starter tests and environment verification script.
- [ ] Verify setup on the user's Windows 11 machine.
- [ ] Capture actual GPU, driver, Python and dependency versions.

## Milestone 1 — Image fundamentals
- [ ] Use a small licensed sample image or user-provided sample.
- [ ] Explain NumPy shape, dtype, indexing and channel order.
- [ ] Demonstrate RGB/BGR and grayscale.
- [ ] Add histogram visualization.
- [ ] Test image loading and invalid inputs.

## Milestone 2 — Filtering and edges
- [ ] Explain convolution and kernels.
- [ ] Compare box, Gaussian and median filtering.
- [ ] Demonstrate Sobel and Canny.
- [ ] Record effects of kernel size and thresholds.
- [ ] Add examples and tests.

## Milestone 3 — Thresholds, contours and morphology
- [ ] Global, adaptive and Otsu thresholding.
- [ ] Erosion, dilation, opening and closing.
- [ ] Contour area, perimeter and bounding boxes.
- [ ] Add examples and failure analysis.

## Milestone 4 — Integration and review
- [ ] Review package API and CLI usability.
- [ ] Add end-to-end tests.
- [ ] Document runtime and memory behavior.
- [ ] Update README with verified outputs.
- [ ] Record lessons learned and next project proposal.

## Definition of done
A milestone is complete only when implementation, tests, documentation and actual verification evidence are present. Planned tasks must not be described as completed.


## Milestone 5 — Visual curriculum and Image Processing Playground
- [x] Add histogram equalization and CLAHE lesson.
- [x] Add contours and connected components lesson.
- [x] Add camera calibration and distortion lesson.
- [x] Add optical flow and motion estimation lesson.
- [x] Add stereo vision and depth estimation lesson.
- [x] Add CNN architecture comparison lesson.
- [x] Add YOLO detection pipeline lesson.
- [x] Add semantic and instance segmentation lesson.
- [x] Add multi-object tracking lesson.
- [x] Add SLAM and 3D reconstruction lesson.
- [x] Add reusable SVG source diagrams, Markdown technical notes and 10 topic-specific CSV fixtures.
- [x] Add a browser Image Processing Playground backed by OpenCV.js/WebAssembly.
- [x] Add Python OpenCV helpers for histogram equalization, CLAHE, contours and connected components.
- [ ] Run Python tests and Ruff in CI and review actual results.
- [ ] Browser-test upload, each operation, histogram, reset and download.
- [ ] Verify responsive behavior and accessibility in a desktop and mobile viewport.
- [ ] Verify GitHub Pages deployment after merge.

### Playground runtime boundary
The static GitHub Pages playground uses OpenCV.js compiled to WebAssembly. It does not call a Python backend and does not use the GTX 1650 CUDA runtime. Python OpenCV remains the reference for offline processing and automated tests. The first OpenCV.js load requires an internet connection.
