# Project 04 — Motion analysis for traffic/video

> Status: implemented and verified offline (EXP-005)
> Track: classical computer vision · optical flow · motion ROI
> Primary output: sparse Lucas–Kanade and dense Farneback flow with vector overlay

![Optical flow analysis flow](../assets/diagrams/optical-flow-analysis.svg)

## Goal

Estimate motion between consecutive frames of a top-down traffic-style video
using both sparse Lucas–Kanade feature tracking and dense Farneback flow, and
visualize the resulting vectors. The motion ROI isolates the roadway from
static roadside structure.

## Frame source, ROI, and assumptions

- **Frame source:** CPU-only grayscale/BGR frame pairs or short local clips
  (bounded to 60 frames) with no network access. Synthetic deterministic scenes
  provide known ground-truth displacement for endpoint-error proxies.
- **Motion ROI:** caller-supplied `(x0, y0, x1, y1)` rectangle; when omitted the
  entire frame is analysed. Roadside static regions should be excluded via ROI.
- **Frame-rate assumptions:** `fps` is caller-declared (default 30), used only
  to report processing FPS relative to real time; it does not infer physical
  speed from pixels.
- **Brightness constancy:** methods assume small, smooth motion and stable
  illumination; large jumps, motion blur, and low texture degrade tracking.

## Plan and verification

1. **Implement `src/cve1/motion.py`** → `MotionConfig`, `SparseTrack`,
   `MotionResult`, `sparse_lk_flow`, `dense_farneback_flow`, `visualize_flow`,
   and `analyze_frame_pair`. Verify with synthetic translation pairs.
2. **Test required failure modes** → low texture, occlusion, large
   displacement, global camera motion, motion blur, ROI bounds, invalid config.
   Verify by `pytest -q`.
3. **Generate evidence** → `scripts/evaluate_motion.py` produces deterministic
   traffic-style frame pairs, vector overlays, endpoint/error proxies,
   stability across pairs, and processing FPS (EXP-005).
4. **Document and verify** → Visual explainer, decisions, experiment log,
   README/TODO navigation, `pytest`, `ruff`, site and sensitive checks.

## Decisions — trade-off — impact

### Sparse + dense flow with explicit failure visibility

- **Decision:** Report both Lucas–Kanade feature tracks and Farneback dense flow
  with vector overlays, plus the number of active tracks and magnitude
  statistics; never fill missing tracks with fabricated vectors.
- **Trade-off:** Two algorithms per pair cost more CPU time than a single method.
- **Impact:** Low-texture or blurred pairs visibly lose tracks instead of
  returning confident but wrong motion; dense flow still covers textureless
  areas with an explicit smoothness prior.
- **Alternatives:** Deep optical flow networks were excluded to keep CPU-only
  base dependencies and reproducible offline tests.

### Endpoint error proxy on synthetic ground truth

- **Decision:** Measure median endpoint error in pixels against known
  synthetic displacement; report processing FPS as `1000 / processing_ms`
  without claiming physical speed accuracy.
- **Trade-off:** Synthetic textures do not reproduce real traffic lighting,
  occlusions, or camera shake.
- **Impact:** Honest, repeatable error and throughput evidence with clear
  limitations for real deployments.

## Recorded verification (EXP-005)

![Sparse and dense vector overlay](assets/samples/motion-vector-overlay.png)

Run `python scripts/evaluate_motion.py` to regenerate the five deterministic
traffic-style frame pairs, vector overlay, and
[flow measurements](assets/samples/motion-evaluation.json). With known ROI
displacement `(0, 8)` px across 5 pairs, sparse Lucas–Kanade tracked 117–118
corners per pair with median endpoint error **0.0 px** and magnitude stability
std **0.0 px**; dense Farneback mean was ≈`(-0.003, 7.94)` px. Mean estimated
processing throughput was **11.51 FPS** (mean 88.785 ms, median 84.489 ms per
pair). `tests/test_motion.py` covers low texture,
occlusion, large displacement, camera motion, blur, ROI bounds, and invalid
configuration.

## Deliberately out of scope

- Converting pixel flow to physical velocity (requires camera calibration and
  a ground-plane model).
- Multi-object tracking, vehicle classification, and deep-learning flow models.
