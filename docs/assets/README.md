# CVExp1 documentation assets

This directory stores reusable source assets for the technical lessons. Public GitHub Pages assets are mirrored or rendered inline under `site/assets/`; the documentation originals remain here so the Wiki, notebooks and future lessons can reference a stable source.

- `diagrams/`: source SVG diagrams for algorithms and pipeline architecture.
- `samples/`: tiny, human-readable numeric samples used in worked examples and unit tests. These are teaching fixtures, not production datasets.

Keep samples small, document units and coordinate conventions, and never overwrite raw project data.
## Sample catalogue

- `samples/grayscale-patch.csv`: 4×4 grayscale intensity matrix.
- `samples/rgb-bgr-pixels.csv`: RGB and OpenCV BGR channel-order examples.
- `samples/threshold-input.csv`: small matrix for manual thresholding.
- `samples/homography-correspondences.csv`: four source/destination point pairs.
- `samples/ransac-match-summary.csv`: illustrative match-count stages.
- `samples/cnn-tensor-shapes.csv`: tensor dimensions through a simple CNN block.
- `samples/detection-evaluation.csv`: toy TP/FP/FN counts for metric arithmetic.

## Diagram catalogue

- `diagrams/vision-pipeline.svg`: end-to-end CV pipeline.
- `diagrams/color-channels.svg`: RGB/BGR channel ordering.
- `diagrams/threshold-morphology.svg`: binary processing sequence.
- `diagrams/geometric-transform.svg`: planar perspective rectification.
- `diagrams/classical-feature-matching.svg`: feature matching and RANSAC stages.
- `diagrams/cnn-feature-hierarchy.svg`: CNN representation hierarchy.
- `diagrams/detection-evaluation.svg`: box matching and metric calculation.
