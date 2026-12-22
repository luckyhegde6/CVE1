# SLAM and 3D reconstruction

## Learning objective
SLAM estimates camera motion while building a map. 3D reconstruction extends image geometry into point clouds, meshes and neural scene representations.

## Visual odometry and SLAM
Visual odometry estimates camera motion incrementally. SLAM additionally maintains a map and may use loop closure to correct accumulated drift. Sensor choice affects scale observability.

## Feature-based front end
Detect and match features, estimate epipolar geometry, recover pose and triangulate landmarks. RANSAC rejects incorrect correspondences.

## Bundle adjustment
Jointly optimize camera poses and 3D landmarks to minimize reprojection error. This nonlinear least-squares problem has gauge freedoms and needs careful initialization.

## Dense reconstruction
Multi-view stereo, depth sensors or learned depth produce dense geometry. Fuse depth into point clouds or volumes, then filter, register and mesh.

## Neural representations
NeRF optimizes a radiance field for novel-view synthesis. 3D Gaussian Splatting represents scenes with explicit anisotropic Gaussians and efficient rasterization.

## Validate geometry
Use reprojection error, trajectory error, point-cloud alignment and completeness. Record calibration, scale source, coordinate frame and units.

## Mathematical foundation
`min₍Tᵢ,Xⱼ₎ Σᵢⱼ ρ(‖π(Tᵢ,Xⱼ) − zᵢⱼ‖²)`

## Implementation sketch
```python
E, inliers = cv2.findEssentialMat(points_a, points_b, K, cv2.RANSAC)
_, R, t, pose_inliers = cv2.recoverPose(E, points_a, points_b, K)
# Triangulate geometrically consistent correspondences.
```

## Worked sample data
See [`../assets/samples/slam-reprojection.csv`](../assets/samples/slam-reprojection.csv) — Synthetic observed/projected feature points and reprojection residuals. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
Monocular scale is ambiguous without an external reference. Textureless surfaces, dynamic objects, rolling shutter and weak parallax destabilize reconstruction. Loop closure and global optimization control drift.

## Exercise
Reconstruct a small static scene from a handheld sequence. Plot camera trajectory and sparse landmarks; inspect reprojection residuals and scale consistency.

## Validation checklist
- [ ] Record sensor, dataset, frame rate and coordinate conventions.
- [ ] State model and association/optimization parameters.
- [ ] Test occlusion, low texture, motion blur and dynamic scenes.
- [ ] Report task-specific metrics and runtime/memory.
