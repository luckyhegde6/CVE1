# Contours and connected components

## Learning objective
Binary images encode foreground membership. Connected components group neighboring pixels; contours trace object boundaries. Together they turn masks into measurable geometric regions.

## Concept and algorithm flow
The visual lesson is [Contours and connected components](../../site/visual-explainers/contours-connected-components.html). Its diagram is stored in [docs/assets/diagrams/contours-connected-components.svg](../assets/diagrams/contours-connected-components.svg).

## 1. Connectivity and topology
A pixel can be connected to its 4 edge-neighbors or its 8 edge-and-corner neighbors. Diagonal contacts therefore form separate objects under 4-connectivity but one object under 8-connectivity. State the chosen connectivity because it changes component counts.

## 2. Connected-component labeling
A labeling algorithm assigns an integer ID to each connected foreground region. For each label, compute area, bounding box and centroid. The background is normally label 0. Filter tiny components only after considering the physical scale of the target.

## 3. Contour tracing
Contours represent boundary point sequences. OpenCV supports retrieval modes such as external contours and full hierarchy, plus chain approximation. Contours support area, perimeter, polygon approximation, convex hull and rotated bounding boxes.

## 4. Geometry and moments
For a binary region, spatial moments summarize area and coordinate-weighted sums. The centroid is (m10/m00, m01/m00) when m00 is nonzero. Degenerate or empty contours need explicit handling.

## 5. Validate shape measurements
Compare component area and contour area: they are related but not identical due to rasterization and boundary conventions. Test touching objects, holes, thin lines, border-touching regions and noisy masks.

## Mathematical foundation
`centroid = (m₁₀ / m₀₀, m₀₁ / m₀₀)   when m₀₀ ≠ 0`

## Implementation sketch
```python
count, labels, stats, centroids = cv2.connectedComponentsWithStats(
    binary_mask, connectivity=8
)
contours, hierarchy = cv2.findContours(
    binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
)
for contour in contours:
    area = cv2.contourArea(contour)
    perimeter = cv2.arcLength(contour, closed=True)
```

## Worked sample data
See [`../assets/samples/connected-components.csv`](../assets/samples/connected-components.csv) — Illustrative component labels, bounding boxes, areas and centroids. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
A poor threshold creates poor geometry. Touching objects merge, holes depend on contour retrieval mode, and diagonal adjacency depends on connectivity. Area thresholds are resolution-dependent unless normalized or tied to camera geometry.

## Worked sample data
See [`../assets/samples/connected-components.csv`](../assets/samples/connected-components.csv) — Illustrative component labels, bounding boxes, areas and centroids. The values are illustrative teaching fixtures, not measured benchmark results.

## Exercise
Create masks with two diagonal squares, two touching circles and a donut. Compare 4- vs 8-connectivity and RETR_EXTERNAL vs RETR_TREE.

## Validation checklist
- [ ] State input shape, dtype, color order and coordinate convention.
- [ ] Record algorithm parameters and software versions.
- [ ] Test at least one nominal case and two failure cases.
- [ ] Measure task-relevant output quality, latency and memory.
- [ ] Preserve a reproducible sample and expected behavior.
