# Stereo vision and depth estimation

## Learning objective
A calibrated stereo pair observes the same scene from two viewpoints. Correspondence search produces disparity; with known baseline and focal length, disparity provides depth.

## Concept and algorithm flow
The visual lesson is [Stereo vision and depth estimation](../../site/visual-explainers/stereo-vision-depth-estimation.html). Its diagram is stored in [docs/assets/diagrams/stereo-vision-depth-estimation.svg](../assets/diagrams/stereo-vision-depth-estimation.svg).

## 1. Rectification
Stereo calibration estimates both cameras and their relative pose. Rectification warps images so corresponding points lie on approximately the same horizontal scanline, reducing correspondence search to one dimension.

## 2. Disparity
For a rectified pair, disparity d = xL − xR. A stereo matcher searches candidate shifts and selects the best local or semi-global correspondence. Textureless regions and repeated patterns create ambiguity.

## 3. Depth from disparity
For a rectified pinhole stereo rig, depth Z is approximately fB/d, where f is focal length in pixels and B is baseline in the same physical unit as Z. Small disparity means large depth and larger relative uncertainty.

## 4. Confidence and invalid regions
Occlusion, reflective surfaces, low texture and borders create invalid disparities. Use left-right consistency, uniqueness checks and speckle filtering; keep a validity mask rather than interpreting every value as depth.

## 5. Metric validation
Validate against known distances and report calibration, baseline, image resolution, disparity range and error versus depth. Depth precision degrades as disparity shrinks.

## Mathematical foundation
`Z = (f · B) / d   ;   σZ ≈ (fB / d²) · σd`

## Implementation sketch
```python
stereo = cv2.StereoSGBM_create(
    minDisparity=0, numDisparities=16 * 8, blockSize=5
)
disparity = stereo.compute(left_rectified, right_rectified).astype("float32") / 16.0
valid = disparity > 0
depth = focal_length_px * baseline_m / np.maximum(disparity, 1e-6)
```

## Worked sample data
See [`../assets/samples/stereo-depth.csv`](../assets/samples/stereo-depth.csv) — Depth examples computed from the rectified stereo relation Z=fB/d. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
The depth equation assumes calibrated, rectified pinhole stereo and consistent units. Incorrect baseline, focal length or rectification causes systematic errors. Do not divide invalid or near-zero disparity values without masking.

## Worked sample data
See [`../assets/samples/stereo-depth.csv`](../assets/samples/stereo-depth.csv) — Depth examples computed from the rectified stereo relation Z=fB/d. The values are illustrative teaching fixtures, not measured benchmark results.

## Exercise
Use a stereo calibration pair with a known baseline. Plot disparity and depth for a planar target at several measured distances.

## Validation checklist
- [ ] State input shape, dtype, color order and coordinate convention.
- [ ] Record algorithm parameters and software versions.
- [ ] Test at least one nominal case and two failure cases.
- [ ] Measure task-relevant output quality, latency and memory.
- [ ] Preserve a reproducible sample and expected behavior.
