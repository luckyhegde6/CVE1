# Object detection evaluation

## Matching protocol
Predictions and ground-truth boxes are matched by class and IoU. Each ground-truth object should be matched at most once under the benchmark's assignment policy. Duplicate predictions generally count as false positives.

## IoU
\(IoU=|A\cap B|/|A\cup B|\), ranging from 0 to 1.

## Precision and recall
\(Precision=TP/(TP+FP)\) and \(Recall=TP/(TP+FN)\). Varying the confidence threshold yields a precision-recall curve. AP summarizes that curve using a specified integration/interpolation convention. mAP averages AP across classes and may also average over multiple IoU thresholds.

## Sample
See [illustrative detection counts](../assets/samples/detection-evaluation.csv). The table is a toy fixture for checking TP/FP/FN arithmetic, not a benchmark result.

## Report the protocol
Dataset/version and split, class mapping, image size, confidence threshold, NMS configuration, IoU threshold(s), AP convention, batch size, device, warm-up and timing method.

## Visual lesson
[Detection evaluation](../../site/visual-explainers/detection-evaluation.html).

## Common interpretation errors
Do not compare mAP values without checking the benchmark protocol. Do not report FPS without specifying batch size, input size, hardware, preprocessing/postprocessing inclusion and measurement method. Detection metrics do not evaluate identity consistency in multi-object tracking.