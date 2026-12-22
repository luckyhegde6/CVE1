# Visual Explainers and Worked Examples

The visual explainer collection is the interactive companion to the CVExp1 Wiki. Each page includes a concept overview, diagrams, algorithm sequence, equations or shape rules, a code sample and practical limitations.

## Interactive lessons

| Topic | Visual lesson | Technical source |
|---|---|---|
| Project lifecycle | [Nine-stage project lifecycle](https://luckyhegde6.github.io/CVE1/visual-explainers/project-lifecycle.html) | [Implementation plan](https://github.com/luckyhegde6/CVE1/blob/main/docs/implementation_plan.md) |
| Image representation | [Pixels and channels](https://luckyhegde6.github.io/CVE1/visual-explainers/image-representation.html) | [CV fundamentals](https://github.com/luckyhegde6/CVE1/wiki/CV-Fundamentals) |
| Convolution | [Filtering and kernels](https://luckyhegde6.github.io/CVE1/visual-explainers/convolution.html) | [CV fundamentals](https://github.com/luckyhegde6/CVE1/wiki/CV-Fundamentals) |
| Edges | [Gradients and Canny](https://luckyhegde6.github.io/CVE1/visual-explainers/edge-detection.html) | [CV fundamentals](https://github.com/luckyhegde6/CVE1/wiki/CV-Fundamentals) |
| Color | [Color spaces and segmentation](https://luckyhegde6.github.io/CVE1/visual-explainers/color-spaces.html) | [Color spaces notes](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/color_spaces.md) |
| Binary processing | [Thresholding and morphology](https://luckyhegde6.github.io/CVE1/visual-explainers/thresholding-morphology.html) | [Thresholding notes](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/thresholding_morphology.md) |
| Geometry | [Geometric transforms and homography](https://luckyhegde6.github.io/CVE1/visual-explainers/geometric-transforms.html) | [Geometry notes](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/geometric_transforms.md) |
| Features | [Feature matching and RANSAC](https://luckyhegde6.github.io/CVE1/visual-explainers/feature-matching-ransac.html) | [Feature notes](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/feature_matching_ransac.md) |
| Deep learning | [CNN feature hierarchy](https://luckyhegde6.github.io/CVE1/visual-explainers/cnn-feature-hierarchy.html) | [CNN notes](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/cnn_feature_hierarchy.md) |
| Evaluation | [Object detection metrics](https://luckyhegde6.github.io/CVE1/visual-explainers/detection-evaluation.html) | [Detection metrics notes](https://github.com/luckyhegde6/CVE1/blob/main/docs/visual_lessons/detection_evaluation.md) |

## What a complete lesson should contain

1. Problem and motivation.
2. Visual intuition and a labelled diagram.
3. Mathematical definition and notation.
4. Algorithm sequence or flowchart.
5. A small worked example or sample data.
6. From-scratch reasoning or pseudocode where it adds value.
7. OpenCV/PyTorch implementation.
8. Expected behavior and validation procedure.
9. Failure modes, assumptions and trade-offs.
10. An exercise and next topic.

## Reusable assets

The source assets live in the main repository under [docs/assets](https://github.com/luckyhegde6/CVE1/tree/main/docs/assets):
- `diagrams/`: SVG pipeline and concept diagrams.
- `samples/`: small CSV fixtures for grayscale, RGB/BGR and thresholding exercises.

The interactive index is [CVExp1 Visual Explainers](https://luckyhegde6.github.io/CVE1/visual-explainers/).