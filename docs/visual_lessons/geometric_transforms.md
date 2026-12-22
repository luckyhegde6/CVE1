# Geometric transforms and homography

## Coordinate conventions
Image coordinates commonly use x increasing rightward and y increasing downward, with origin at the top-left. Keep coordinate order consistent: OpenCV point arrays conventionally store (x,y), while NumPy indexing is image[y,x].

## Affine transform
\(p'=Ap+t\), where \(A\) is 2×2 and \(t\) is translation. Affine transforms preserve straight lines and parallelism but not necessarily lengths or angles.

## Homography
For planar projective mapping, homogeneous points satisfy \(p'\sim Hp\), where H is 3×3 and defined up to scale. Four non-collinear point correspondences provide the minimum constraints. RANSAC is commonly used when correspondences include outliers.

## Workflow
Select correspondences → validate spatial distribution → estimate H → inspect inliers/reprojection error → warp → inspect alignment at corners and edges.

## Sample
The [four-point correspondence fixture](../assets/samples/homography-correspondences.csv) maps a source quadrilateral to a 420×297 destination rectangle.

## Code
```python
H, inliers = cv2.findHomography(src_points, dst_points, cv2.RANSAC, 4.0)
warped = cv2.warpPerspective(image, H, (output_width, output_height))
```

## Assumptions and failure modes
A single homography is appropriate for a planar scene or pure camera rotation. Depth variation and parallax violate the single-plane model. Nearly collinear points and clustered correspondences make the estimate poorly conditioned.

## Visual lesson
[Geometric transforms](../../site/visual-explainers/geometric-transforms.html).