# Classical Computer Vision

## Features and descriptors
- Harris detects corner-like structures from the local gradient second-moment matrix.
- SIFT builds scale-space extrema and descriptors; ORB combines oriented FAST keypoints with rotated BRIEF descriptors.
- Descriptors encode local appearance for matching across views.

## Matching and geometry
1. Detect keypoints and compute descriptors.
2. Match descriptors using an appropriate distance.
3. Apply a ratio or cross-check filter.
4. Estimate geometric transform with RANSAC.
5. Inspect inlier ratio and reprojection error.

For a homography, (x' \sim Hx), where homogeneous image points are related by a 3×3 matrix up to scale. RANSAC handles outliers but depends on a suitable inlier threshold and enough spatially distributed correspondences.

## Other methods
Hough transforms detect parametric lines/circles; template matching compares local similarity; background subtraction models changing pixels for motion segmentation.

## Experiments
Test blur, scale, rotation, viewpoint, illumination, repetitive texture and low-texture scenes. Report keypoints, match count, inlier ratio, reprojection error and runtime.

## Limitations
Handcrafted features can fail under large viewpoint/lighting changes, motion blur, repeated patterns and textureless regions. RANSAC can produce unstable models with poor correspondence geometry.
## Visual walkthroughs
- [Geometric transforms and homography](https://luckyhegde6.github.io/CVE1/visual-explainers/geometric-transforms.html)
- [Feature matching and RANSAC](https://luckyhegde6.github.io/CVE1/visual-explainers/feature-matching-ransac.html)

Report not only the final transform but also the inlier count, inlier ratio, reprojection threshold and spatial distribution of correspondences.
