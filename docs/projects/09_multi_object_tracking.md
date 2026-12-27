# Project 09 — Multi-object vehicle/person tracking

> Status: implemented and verified offline (EXP-007)
> Track: classical computer vision · detection association · identity lifecycle
> Primary output: deterministic detection-to-track association and MOT metrics

![Tracking lifecycle flow](../assets/diagrams/multi-object-tracking.svg)

## Goal

Associate frame-by-frame detector boxes into persistent object tracks with an
explicit active/lost/finished lifecycle, lost-track recovery, trajectory
visualization, and standard multi-object tracking metrics (MOTA, IDF1, HOTA,
ID switches).

## Detector, tracker, identity, and evaluation protocol

- **Detector input:** caller-supplied `Detection(frame, bbox, confidence,
  label)` list; no detector weights are bundled or downloaded. Evaluation uses
  deterministic synthetic detections with known object identities.
- **Association:** IoU cost with optional constant-velocity centre prediction
  and distance gate; deterministic greedy matching in ascending cost order;
  near-duplicate detections in the same frame are suppressed before matching.
- **Identity lifecycle:** new detections create tentative tracks; active tracks
  require `min_hits`; missing tracks become `lost` for up to `max_age` frames
  and recover their original ID on re-match, otherwise `finished`.
- **Evaluation:** greedy IoU ≥ 0.5 frame matching against ground truth; reports
  MOTA = `1 − (FP + FN + IDSW) / GT`, IDF1 from identity-matched TP/FP/FN, and
  HOTA = `sqrt(DetA · AssA)` (α = 0.5), plus ID switches and processing FPS.

## Plan and verification

1. **Implement `src/cve1/tracking.py`** → `DetectionConfig`, `Detection`,
   `Track`, `Tracker`, `run_tracking_sequence`, `evaluate_tracking`,
   `visualize_tracks`. Verify with deterministic synthetic sequences.
2. **Test failure modes** → crossings, occlusions, camera motion, duplicate
   detections, re-entry after `max_age`, invalid boxes/config. Verify by
   `pytest -q`.
3. **Generate evidence** → `scripts/evaluate_tracking.py` renders a 60-frame
   traffic sequence, trajectory overlay, and measured metrics (EXP-007).
4. **Document and verify** → Visual explainer, decision, experiment record,
   navigation, `pytest`, `ruff`, site and sensitive checks.

## Decisions — trade-off — impact

### IoU + velocity greedy association

- **Decision:** Deterministic greedy matching on IoU with optional bounded
  constant-velocity prediction; no Hungarian solver or appearance embeddings.
- **Trade-off:** Dense crowds with heavy overlap can mis-associate where
  global optimization or Re-ID features would help.
- **Impact:** Zero new dependencies, reproducible identity lifecycle with
  explicit lost-track recovery, and measurable ID switches/HOTA.
- **Alternatives:** Deep SORT with Re-ID embeddings was deferred because it
  requires model weights and a licensed re-identification dataset.

## Recorded verification (EXP-007)

![Tracking trajectories](assets/samples/tracking-overlay.png)

Run `python scripts/evaluate_tracking.py` to regenerate the 60-frame synthetic
detection sequence, trajectory overlay, and
[tracking metrics](assets/samples/tracking-evaluation.json). With 3 objects,
jitter, a 4-frame pedestrian occlusion, duplicate detections, and 2 false
positives: **MOTA 0.9667**, **IDF1 0.9832**, **HOTA 0.9834** (DetA 0.967,
AssA 1.0), **0 ID switches**, 176 TP / 2 FP / 4 FN, 9.350 ms association
runtime (≈6417 FPS association-only, excluding any detector).
`tests/test_tracking.py` documents crossing-induced ID switches and validates
occlusion recovery, re-entry, duplicates, and camera motion.

## Deliberately out of scope

- Real detector inference (YOLO/Faster R-CNN), appearance embeddings, and
  camera-compensated motion models.
