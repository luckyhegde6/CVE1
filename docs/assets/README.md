# CVExp1 documentation assets

This directory stores reusable source assets for technical lessons. Public GitHub Pages assets are mirrored under `site/assets/`; these documentation originals remain the source for the Wiki, notebooks and future lessons.

## Samples
- `samples/grayscale-patch.csv`: grayscale intensity matrix.
- `samples/rgb-bgr-pixels.csv`: RGB and OpenCV BGR channel-order examples.
- `samples/threshold-input.csv`: matrix for manual thresholding.
- `samples/homography-correspondences.csv`: source/destination point pairs.
- `samples/ransac-match-summary.csv`: illustrative match-count stages.
- `samples/cnn-tensor-shapes.csv`: tensor dimensions through a CNN block.
- `samples/detection-evaluation.csv`: toy TP/FP/FN counts.
- `samples/histogram-equalization.csv`: synthetic intensity histogram and CDF.
- `samples/connected-components.csv`: component statistics and centroids.
- `samples/calibration-observations.csv`: checkerboard image/world correspondences.
- `samples/optical-flow-vectors.csv`: synthetic motion vectors.
- `samples/stereo-depth.csv`: disparity-to-depth calculations.
- `samples/cnn-architecture-tradeoffs.csv`: approximate model complexity reference values.
- `samples/yolo-candidate-boxes.csv`: synthetic detector candidates and NMS outcome.
- `samples/segmentation-confusion-matrix.csv`: illustrative pixel-class confusion counts.
- `samples/tracking-associations.csv`: synthetic frame-to-track associations.
- `samples/slam-reprojection.csv`: observed/projected feature points and residuals.

## Diagrams
- `diagrams/vision-pipeline.svg`: end-to-end CV pipeline.
- `diagrams/color-channels.svg`: RGB/BGR channel ordering.
- `diagrams/threshold-morphology.svg`: binary processing sequence.
- `diagrams/geometric-transform.svg`: planar perspective rectification.
- `diagrams/classical-feature-matching.svg`: feature matching and RANSAC.
- `diagrams/cnn-feature-hierarchy.svg`: CNN representation hierarchy.
- `diagrams/detection-evaluation.svg`: box matching and metrics.
- `diagrams/histogram-equalization-clahe.svg`: Histogram equalization and CLAHE.
- `diagrams/contours-connected-components.svg`: Contours and connected components.
- `diagrams/camera-calibration-distortion.svg`: Camera calibration and distortion.
- `diagrams/optical-flow-motion-estimation.svg`: Optical flow and motion estimation.
- `diagrams/stereo-vision-depth-estimation.svg`: Stereo vision and depth estimation.
- `diagrams/cnn-architecture-comparison.svg`: CNN architecture comparison.
- `diagrams/yolo-detection-pipeline.svg`: YOLO detection pipeline.
- `diagrams/semantic-instance-segmentation.svg`: Semantic and instance segmentation.
- `diagrams/multi-object-tracking.svg`: Multi-object tracking.
- `diagrams/slam-3d-reconstruction.svg`: SLAM and 3D reconstruction.

All CSV fixtures are deliberately small teaching examples, not production datasets or benchmark results.
