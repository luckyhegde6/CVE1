# Project 10 — Visual odometry, sparse mapping, and loop closure

> Status: implemented and verified offline (EXP-008)
> Track: classical computer vision · feature matching · essential matrix · pose graph
> Primary output: monocular visual odometry, sparse 3D map, loop-closure report

![Visual odometry and pose graph flow](../assets/diagrams/visual-odometry-flow.svg)

## Goal

Estimate camera motion from a monocular image sequence, triangulate a bounded
sparse 3D map, maintain a pose graph with loop-closure detection, and report
trajectory and reprojection error against known synthetic ground truth.

## Sensor, frames, calibration, and map outputs

- **Sensor assumptions:** calibrated pinhole camera, known intrinsics `K` and
  distortion `D`, monocular frames captured at sufficient frame rate for small
  inter-frame motion and static scene points; no IMU or stereo baseline.
- **Coordinate frames:** camera 1 at pose `(R=I, t=0)`; world coordinates grow
  by chaining relative `R, t` from `cv2.recoverPose`. Translation is **unit
  scale** unless the caller declares `scale` (metres per unit translation);
  monocular scale ambiguity is explicit and never silently resolved.
- **Outputs:** per-frame world poses, inlier counts, reprojection error, a
  capped sparse 3D point cloud, loop-closure pairs, and a top-down trajectory
  visualization under `docs/assets/samples/`.

## Plan and verification

1. **Implement `src/cve1/vo.py`** → `VOConfig`, `Pose`, `VOResult`,
   `extract_and_match`, `estimate_relative_pose`, `run_visual_odometry`,
   `evaluate_trajectory`, `visualize_map`. Verify with synthetic 3D scenes.
2. **Test required failure modes** → low texture, motion blur, scale ambiguity,
   loop closure, accumulated drift, invalid config. Verify by `pytest -q`.
3. **Generate evidence** → `scripts/evaluate_vo.py` renders a deterministic
   camera trajectory over a 3D point scene and records trajectory RMSE,
   reprojection error, map size, loop closures, and runtime (EXP-008).
4. **Document and verify** → Visual explainer, decisions, experiment record,
   navigation, `pytest`, `ruff`, site and sensitive checks.

## Decisions — trade-off — impact

### ORB + essential matrix with bounded map

- **Decision:** Use ORB features, Lowe ratio-test matching, RANSAC essential
  matrix + `recoverPose`, and triangulate inlier 3D points with a capped map;
  propagate loop-closure corrections over translation edges in the pose graph.
- **Trade-off:** No bundle adjustment, semantic landmarks, or loop-closing
  optimization of rotations; drift grows on long untextured paths.
- **Impact:** CPU-only, deterministic, measurable baseline that reports scale
  ambiguity and drift instead of hiding them.
- **Alternatives:** Full factor-graph SLAM (g2o/GTSAM) was deferred because it
  adds native/C++ dependencies and real-world sensor calibration evidence.

## Recorded verification (EXP-008)

![Top-down trajectory and sparse map](assets/samples/vo-map.png)

Run `python scripts/evaluate_vo.py` to regenerate the 18-frame synthetic 3D
scene, near-loop trajectory, top-down map, and
[VO metrics](assets/samples/vo-evaluation.json). Similarity-aligned trajectory
RMSE was **0.0788** with fitted scale factor **0.2968** (monocular scale
ambiguity is explicit), mean reprojection error **0.2881 px**, **2173** sparse
map points, **5** loop-closure pairs, 0 failed frames, and 2132.487 ms CPU
runtime. `tests/test_vo.py` covers low texture, heavy blur, zero-parallax
degenerate geometry, scale proportionality, and loop-closure matching.

## Deliberately out of scope

- Dense SLAM, RGB-D depth fusion, IMU coupling, and dynamic-scene masking.
- Real camera calibration capture and dataset-download runners.
