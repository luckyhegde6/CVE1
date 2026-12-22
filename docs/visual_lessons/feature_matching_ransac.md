# Feature matching and RANSAC

## Pipeline
Detect repeatable keypoints → compute descriptors → match by descriptor distance → filter ambiguous matches → robustly estimate geometry → inspect inliers.

ORB uses oriented FAST keypoints and rotated BRIEF descriptors. Binary ORB descriptors should be compared with Hamming distance, not Euclidean distance.

## Ratio test
For nearest and second-nearest descriptor distances \(d_1,d_2\), accept a match when \(d_1 < \tau d_2\). The ratio \(\tau\) is a tunable ambiguity filter, not a universal constant.

## RANSAC iteration budget
\(N\geq\log(1-c)/\log(1-w^s)\), where c is desired confidence, w is estimated inlier fraction and s is minimal sample size. This is a planning approximation under independent sampling assumptions.

## Reproducible experiment
Record keypoints, raw matches, ratio-filtered matches, inlier count/ratio, reprojection threshold, transform, runtime and image pair. Evaluate blur, repeated texture, low texture, scale and viewpoint changes.

## Sample
See [RANSAC match counts](../assets/samples/ransac-match-summary.csv) for an illustrative pipeline summary.

## Code
See the [ORB + RANSAC example](../../site/visual-explainers/feature-matching-ransac.html).

## Failure modes
Incorrect descriptors, repeated patterns, poor spatial distribution, motion blur, insufficient overlap and non-planar scenes can produce a plausible-looking but incorrect transform.