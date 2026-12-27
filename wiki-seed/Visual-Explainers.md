# Visual Explainers and Worked Examples

The visual explainer collection is the interactive companion to the CVExp1 Wiki. Lessons connect intuition, mathematics, diagrams, algorithm sequences, implementation sketches, validation and failure modes.

## Image Processing Playground

[Open the Image Processing Playground](https://luckyhegde6.github.io/CVE1/visual-explainers/image-processing-playground.html) to upload an image and run OpenCV.js/WebAssembly operations locally in the browser:
- Grayscale and HSV channel extraction.
- Global histogram equalization and CLAHE.
- Gaussian and median smoothing.
- Global and adaptive thresholding.
- Canny edges and Sobel gradient magnitude.
- Intensity histogram and downloadable output.

The browser playground is a learning tool. Python OpenCV remains the offline reference for reproducible experiments and automated tests. The browser build does not use the user's NVIDIA CUDA GPU.

## Interactive lessons

| Topic | Visual lesson | Technical source |
|---|---|---|
| Histogram equalization and CLAHE | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/histogram-equalization-clahe.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/histogram_equalization_clahe.md) |
| Contours and connected components | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/contours-connected-components.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/contours_connected_components.md) |
| Camera calibration and distortion | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/camera-calibration-distortion.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/camera_calibration_distortion.md) |
| Optical flow and motion estimation | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/optical-flow-motion-estimation.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/optical_flow_motion_estimation.md) |
| Stereo vision and depth estimation | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/stereo-vision-depth-estimation.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/stereo_vision_depth_estimation.md) |
| CNN architecture comparison | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/cnn-architecture-comparison.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/cnn_architecture_comparison.md) |
| YOLO detection pipeline | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/yolo-detection-pipeline.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/yolo_detection_pipeline.md) |
| Semantic and instance segmentation | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/semantic-instance-segmentation.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/semantic_instance_segmentation.md) |
| Multi-object tracking | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/multi-object-tracking.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/multi_object_tracking.md) |
| SLAM and 3D reconstruction | [Interactive lesson](https://luckyhegde6.github.io/CVE1/visual-explainers/slam-3d-reconstruction.html) | [Markdown](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/slam_3d_reconstruction.md) |

## Existing foundational lessons
- [Image representation](https://luckyhegde6.github.io/CVE1/visual-explainers/image-representation.html)
- [Convolution and filtering](https://luckyhegde6.github.io/CVE1/visual-explainers/convolution.html)
- [Gradients and Canny](https://luckyhegde6.github.io/CVE1/visual-explainers/edge-detection.html)
- [Color spaces and segmentation](https://luckyhegde6.github.io/CVE1/visual-explainers/color-spaces.html)
- [Thresholding and morphology](https://luckyhegde6.github.io/CVE1/visual-explainers/thresholding-morphology.html)
- [Geometric transforms](https://luckyhegde6.github.io/CVE1/visual-explainers/geometric-transforms.html)
- [Feature matching and RANSAC](https://luckyhegde6.github.io/CVE1/visual-explainers/feature-matching-ransac.html)
- [CNN feature hierarchy](https://luckyhegde6.github.io/CVE1/visual-explainers/cnn-feature-hierarchy.html)
- [Object detection evaluation](https://luckyhegde6.github.io/CVE1/visual-explainers/detection-evaluation.html)


## Verified project walkthroughs
Each implemented project's visual guide now links to a browser-verified
walkthrough with sample files, measured results, and Playwright screenshots:
[Project Walkthroughs](Project-Walkthroughs) ·
[GitHub Pages walkthroughs](https://luckyhegde6.github.io/CVE1/project-walkthroughs.html).

## Worked sample fixtures

All values below are small illustrative teaching fixtures, not production data or benchmark results.

- [Histogram counts and CDF](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/histogram-equalization.csv)
- [Connected-component statistics](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/connected-components.csv)
- [Camera calibration observations](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/calibration-observations.csv)
- [Optical-flow vectors](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/optical-flow-vectors.csv)
- [Stereo disparity and depth](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/stereo-depth.csv)
- [CNN architecture trade-offs](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/cnn-architecture-tradeoffs.csv)
- [YOLO candidate boxes and NMS](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/yolo-candidate-boxes.csv)
- [Segmentation confusion matrix](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/segmentation-confusion-matrix.csv)
- [Tracking associations](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/tracking-associations.csv)
- [SLAM reprojection residuals](https://github.com/luckyhegde6/CVE1/blob/main/docs/assets/samples/slam-reprojection.csv)

## Lesson quality standard
1. Problem and motivation.
2. Visual intuition and labelled diagram.
3. Mathematical definition and notation.
4. Algorithm sequence or flowchart.
5. Small worked example or sample data.
6. OpenCV/PyTorch implementation.
7. Expected behavior and validation procedure.
8. Failure modes, assumptions and trade-offs.
9. Exercise and next topic.

Reusable source diagrams and samples live under [docs/assets](https://github.com/luckyhegde6/CVE1/tree/main/docs/assets).
