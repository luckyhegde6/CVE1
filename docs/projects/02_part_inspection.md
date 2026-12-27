# Project 02 — Industrial part counting and shape inspection

> Status: implemented and verified offline (EXP-002)
> Track: classical computer vision · connected components · contours
> Primary output: deterministic part-counting API, CLI, annotated report, tests

![Part inspection pipeline](../assets/diagrams/part-inspection-pipeline.svg)

## Goal

Count and classify high-contrast machined parts in a top-down inspection image
and report per-part geometry (area, bounding box, circularity, solidity, shape
class, border contact). The pipeline combines grayscale normalization,
thresholding, morphology, external contour extraction, and connected-component
labeling, then renders an annotated copy of the input.

## Inspection scenario and foreground assumptions

- **Scenario:** Parts on a uniform, dark conveyor/table under even overhead
  lighting, captured from above with minimal perspective distortion. Bright
  metallic parts form distinct foreground blobs against a dark background.
- **Foreground assumptions:** Foreground intensity exceeds the configured
  threshold; parts are separated by at least one background pixel unless
  explicitly documented as touching; part scale fits within `min_area` and
  `max_area`; holes inside a part do not represent separate parts.
- **Known limitation:** Touching parts merge into one connected component; the
  inspector reports the merged component rather than inventing a split. A
  distance-transform/watershed splitter is a documented follow-up.

## Count and shape criteria

- **Count:** number of connected foreground components passing the area,
  circularity, solidity, and border-contact filters.
- **Shape classification:** `circle` when solidity ≥ 0.85, circularity ≥ 0.88,
  bbox extent (area / bounding-box area) < 0.90, and 0.80 ≤ aspect ≤ 1.25;
  `square` when solidity ≥ 0.85, extent ≥ 0.85 and 0.75 ≤ aspect ≤ 1.25;
  `rectangle` when solidity ≥ 0.85 and extent ≥ 0.70; otherwise `unknown`.
  Extent separates rounded discs (~0.78–0.82) from squares (~0.99) after
  blur/morphology smoothing.
- **Border contact:** a component touching x=0, y=0, x=W−1, or y=H−1 is flagged
  `touches_border=True`; `exclude_border=True` removes those from the count.
- **Evaluation:** count accuracy = `1 - |count - expected| / max(1, expected)`
  clipped to [0, 1]. When expected boxes are supplied, instance
  precision/recall/F1 use greedy IoU ≥ 0.5 matching.

## Plan and verification

1. **Implement `src/cve1/inspection.py`** → Typed `InspectionConfig`,
   `PartRegion`, `InspectionResult`, `inspect_parts`, `evaluate_inspection`;
   reuse `cve1.processing.to_grayscale` and keep input images immutable.
   Verify with unit tests for known synthetic scenes.
2. **Test required edge cases** → touching objects, parts with holes,
   border-touching objects, salt/pepper noise, empty masks, invalid config,
   and deterministic output. Verify by `pytest -q`.
3. **Add reproducible evidence** → `scripts/evaluate_inspection.py` generates a
   deterministic fixture with known ground-truth boxes, writes annotated output
   and measured JSON under `docs/assets/samples/`, and records runtime,
   precision, recall, and count accuracy.
4. **Document and verify** → Visual explainer, decisions, experiment record
   (EXP-002), README/TODO navigation, `pytest`, `ruff`, site and sensitive
   checks.

## Assumptions and acceptance criteria

- Python 3.10+, NumPy, OpenCV only; no new runtime dependencies.
- uint8 grayscale or BGR input; output annotated image is BGR copy.
- Empty foreground produces zero parts and an unmodified annotation copy.
- Invalid threshold, kernel, or negative filters raise `ValueError`.
- Deterministic ordering by component label for a fixed input and config.
- `evaluate_inspection` reports measured precision/recall/accuracy only for
  supplied ground truth and never claims detection quality on unlabelled data.

## Decisions — trade-off — impact

### Connected components on filled external contours

- **Decision:** Threshold and apply small morphological open/close, extract
  external contours, fill them into a mask, then run 8-connected component
  labeling and measure shape features per component.
- **Trade-off:** Internal holes are ignored by design, and touching parts count
  as one component.
- **Impact:** Hole count does not inflate part count, and labeling is stable;
  split heuristics require a separate measured stage.
- **Alternatives:** `RETR_CCOMP` hierarchy counting would treat holes as extra
  regions and require explicit parent/child filtering; watershed splitting was
  deferred until touching-part evidence exists.

### Deterministic synthetic ground truth

- **Decision:** Use a seeded, self-authored part scene with known bounding boxes
  for measurable accuracy, precision, recall, and runtime.
- **Trade-off:** Does not validate real camera lighting, specular highlights, or
  motion blur.
- **Impact:** Reproducible CPU-only regression evidence with no dataset license
  or download requirement; real-line validation remains a follow-up.

## Recorded verification (EXP-002)

![Annotated inspection output](assets/samples/part-inspection-annotated.png)

Run `python scripts/evaluate_inspection.py` to regenerate the deterministic
fixture (`seed=20261226`), annotated image, and
[measurement JSON](assets/samples/part-inspection-evaluation.json). On the
synthetic scene (circle, square, rectangle, washer with hole, border plate, and
30 salt-noise speckles), `exclude_border=True` produced **4/4 parts** with
count accuracy **1.0**, instance precision **1.0**, recall **1.0**, and
17.184 ms end-to-end runtime at 360×240. Touching parts, empty masks, invalid
configurations, and input immutability are covered by `tests/test_inspection.py`.

## Deliberately out of scope

- Watershed/distance-transform splitting of touching parts.
- Perspective rectification, camera calibration, and depth-based segmentation.
- Deep-learning detectors or OCR of part labels.
