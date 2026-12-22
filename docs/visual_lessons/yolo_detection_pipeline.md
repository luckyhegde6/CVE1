# YOLO detection pipeline

## Learning objective
YOLO-style detectors predict object locations and classes in one forward pass. A deployed detector also includes preprocessing, decoding, confidence filtering, NMS and coordinate restoration.

## Input preprocessing
Resize or letterbox to model input size, normalize values and retain scale/padding metadata for mapping boxes back to the original image.

## Backbone, neck and head
The backbone extracts features, the neck fuses multi-scale representations and detection heads predict box and class outputs.

## Decode predictions
Outputs are decoded into candidate boxes and scores. Tensor layout, activations and score semantics vary by model generation and export format.

## Confidence and NMS
Confidence filtering removes weak candidates. Non-maximum suppression suppresses highly overlapping lower-score boxes, often class-wise.

## Evaluate end-to-end
Measure mAP under a documented protocol, class-wise precision/recall, latency including preprocessing/postprocessing, memory and small-object failures.

## Mathematical foundation
`IoU(A,B) = |A ∩ B| / |A ∪ B|`

## Implementation sketch
```python
from ultralytics import YOLO
model = YOLO('yolo11n.pt')
results = model.predict('image.jpg', imgsz=640, conf=0.25, iou=0.7, device='cpu')
```

## Worked sample data
See [`../assets/samples/yolo-candidate-boxes.csv`](../assets/samples/yolo-candidate-boxes.csv) — Synthetic detection candidates illustrating confidence filtering and duplicate suppression. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
Pin model and library versions. Do not compare mAP across different datasets or protocols. GTX 1650 may require a smaller model and input size; benchmark the actual runtime.

## Exercise
Profile a fixed image set and separate preprocessing, inference and postprocessing time. Inspect false positives and missed small objects.

## Validation checklist
- [ ] Freeze the dataset split and evaluation protocol.
- [ ] Record architecture, weights, preprocessing and versions.
- [ ] Measure task metrics, latency and peak memory on target hardware.
- [ ] Inspect class-wise and difficult-case errors.
