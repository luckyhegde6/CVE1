# Camera calibration and distortion

## Learning objective
A camera maps 3D scene points to 2D pixels. Calibration estimates intrinsic parameters and lens distortion so image measurements and geometric projections become more trustworthy.

## Concept and algorithm flow
The visual lesson is [Camera calibration and distortion](../../site/visual-explainers/camera-calibration-distortion.html). Its diagram is stored in [docs/assets/diagrams/camera-calibration-distortion.svg](../assets/diagrams/camera-calibration-distortion.svg).

## 1. Pinhole camera model
A 3D point in camera coordinates projects through focal lengths fx, fy and principal point (cx, cy). The intrinsic matrix K maps normalized camera coordinates to pixels. Extrinsics R and t map world coordinates into the camera frame.

## 2. Lens distortion
Radial distortion bends straight lines outward or inward; tangential distortion arises from lens/sensor alignment. Common models use radial coefficients k1,k2,k3 and tangential coefficients p1,p2. Wide-angle lenses may require a fisheye model.

## 3. Calibration observations
Capture a planar checkerboard or ChArUco target across varied positions, distances and orientations. Detect corners, associate them with known board coordinates, and solve for K, distortion coefficients and per-view poses.

## 4. Reprojection error
Project calibration object points back into the image and compare them with detected corners. RMS reprojection error is a useful aggregate, but inspect per-image residuals and spatial patterns; a low average can hide weak coverage.

## 5. Undistort and validate
Use cv2.undistort or precomputed remap maps. Compare straight lines, image borders and known measurements before/after correction. Keep calibration tied to resolution, focus, zoom and camera configuration.

## Mathematical foundation
`s · [u v 1]ᵀ = K [R | t] [X Y Z 1]ᵀ`

## Implementation sketch
```python
ok, K, dist, rvecs, tvecs = cv2.calibrateCamera(
    object_points, image_points, image_size, None, None
)
undistorted = cv2.undistort(frame, K, dist)
```

## Worked sample data
See [`../assets/samples/calibration-observations.csv`](../assets/samples/calibration-observations.csv) — Synthetic checkerboard image/world coordinate correspondences. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
Poorly distributed views, blurry corners, incorrect board dimensions, autofocus changes and mixing resolutions weaken calibration. Calibration does not automatically solve rolling shutter, motion blur or all wide-angle projection effects.

## Worked sample data
See [`../assets/samples/calibration-observations.csv`](../assets/samples/calibration-observations.csv) — Synthetic checkerboard image/world coordinate correspondences. The values are illustrative teaching fixtures, not measured benchmark results.

## Exercise
Calibrate from 15–25 checkerboard views. Plot per-view reprojection errors and compare straight-line curvature before and after undistortion.

## Validation checklist
- [ ] State input shape, dtype, color order and coordinate convention.
- [ ] Record algorithm parameters and software versions.
- [ ] Test at least one nominal case and two failure cases.
- [ ] Measure task-relevant output quality, latency and memory.
- [ ] Preserve a reproducible sample and expected behavior.
