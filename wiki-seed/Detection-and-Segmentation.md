# Detection, Segmentation and Tracking

## Object detection
A detector predicts object classes and localized boxes. Study two-stage R-CNN/Faster R-CNN, one-stage SSD/RetinaNet/YOLO and transformer-based DETR families.

## Evaluation
Intersection over Union is (IoU=|A\cap B|/|A\cup B|). Precision and recall depend on confidence threshold and matching policy. Average Precision summarizes a precision-recall curve; mAP averages AP over classes and sometimes IoU thresholds. Always state the evaluation protocol.

## Segmentation
- Semantic: class per pixel.
- Instance: separate mask per object.
- Panoptic: unified semantic and instance representation.
- Architectures: U-Net, DeepLab, Mask R-CNN and Segment Anything.

Use IoU/Dice for masks and inspect boundaries, small objects and class-specific behavior.

## Tracking
Tracking associates detections across frames. Evaluate identity consistency and localization using appropriate MOT metrics, not detection mAP alone. Examine ID switches, missed tracks, occlusion recovery and false tracks.

## Deployment concerns
Input resize/letterbox, confidence/NMS settings, class maps, frame sampling, batch size and device placement can change behavior. Benchmark the full pipeline, not just model forward time.
## Visual walkthrough
- [Object detection evaluation](https://luckyhegde6.github.io/CVE1/visual-explainers/detection-evaluation.html)

Before comparing AP/mAP, state the IoU protocol, confidence/NMS configuration, dataset split and class mapping. For tracking, add identity-aware metrics separately.
