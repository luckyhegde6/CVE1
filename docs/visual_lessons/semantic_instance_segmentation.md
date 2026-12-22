# Semantic and instance segmentation

## Learning objective
Segmentation predicts labels at pixel or region level. Semantic segmentation labels every pixel by class; instance segmentation additionally separates individual objects.

## Semantic segmentation
A model outputs per-pixel class logits [N,C,H,W]. Softmax or argmax produces a class map. Multiple objects of one class share the same semantic label.

## Instance segmentation
Instance methods predict object instances, usually with a class, box and mask. Mask R-CNN adds a mask branch to a region-based detector; real-time methods may use prototype masks.

## Loss functions
Cross-entropy supervises per-pixel probabilities. Dice and IoU losses address overlap and class imbalance. Instance pipelines combine classification, box regression and mask losses.

## Evaluation
Semantic tasks commonly report mean IoU and per-class IoU. Instance tasks use mask AP across IoU thresholds. Specify ignore labels and mask interpolation.

## Data and deployment
Masks need consistent IDs and geometry. Use nearest-neighbor interpolation for categorical masks. Full-resolution masks can be memory-intensive.

## Mathematical foundation
`IoUₖ = TPₖ / (TPₖ + FPₖ + FNₖ)   ·   mIoU = (1/C) Σₖ IoUₖ`

## Implementation sketch
```python
logits = model(images)                 # [N, classes, H, W]
predicted_mask = logits.argmax(dim=1)  # [N, H, W]
loss = torch.nn.functional.cross_entropy(logits, target_mask, ignore_index=255)
```

## Worked sample data
See [`../assets/samples/segmentation-confusion-matrix.csv`](../assets/samples/segmentation-confusion-matrix.csv) — Illustrative class confusion counts for pixel-level metric calculations. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
Class imbalance, annotation boundary noise, ignored regions and resize interpolation distort metrics. Never use bilinear interpolation for integer class-ID masks.

## Exercise
Build a small semantic segmentation baseline and compare cross-entropy with Dice-augmented loss; visualize class-wise IoU and boundary errors.

## Validation checklist
- [ ] Record sensor, dataset, frame rate and coordinate conventions.
- [ ] State model and association/optimization parameters.
- [ ] Test occlusion, low texture, motion blur and dynamic scenes.
- [ ] Report task-specific metrics and runtime/memory.
