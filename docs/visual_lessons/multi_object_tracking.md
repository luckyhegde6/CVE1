# Multi-object tracking

## Learning objective
Multi-object tracking associates detections across frames to maintain consistent identities. Tracking quality depends on detection, motion prediction, appearance and data association.

## Tracking-by-detection
A detector produces boxes per frame. The tracker predicts tracks, computes association costs, matches detections, updates matched tracks and manages unmatched tracks.

## Motion model
A Kalman filter estimates state such as box center, aspect ratio, height and velocities. Prediction advances state; measurement update corrects it.

## Data association
Hungarian assignment solves a global minimum-cost matching problem. Costs can combine IoU, Mahalanobis distance and appearance embeddings. Gating rejects implausible matches.

## Track lifecycle
Tracks move through tentative, confirmed and lost/deleted states. Birth and termination thresholds trade stability against responsiveness.

## Evaluation
MOTA summarizes detection and identity errors; IDF1 measures identity-consistent detection; HOTA balances detection and association.

## Mathematical foundation
`Cost(i,j) = λ(1 − IoUᵢⱼ) + (1 − λ) · appearance_distanceᵢⱼ`

## Implementation sketch
```python
for frame in video:
    detections = detector(frame)
    tracks.predict()                 # Kalman prediction
    matches, unmatched = associate(tracks, detections)
    tracks.update(matches)
    tracks.manage(unmatched)         # births, lost and removed tracks
```

## Worked sample data
See [`../assets/samples/tracking-associations.csv`](../assets/samples/tracking-associations.csv) — Synthetic detections and track associations illustrating identity continuity. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
Occlusion, camera motion, similar objects, missed detections and frame-rate changes cause identity switches. Tracking metrics must be reported separately from detector mAP.

## Exercise
Compare IoU-only association with appearance-assisted matching on a short clip containing crossings and occlusions.

## Validation checklist
- [ ] Record sensor, dataset, frame rate and coordinate conventions.
- [ ] State model and association/optimization parameters.
- [ ] Test occlusion, low texture, motion blur and dynamic scenes.
- [ ] Report task-specific metrics and runtime/memory.
