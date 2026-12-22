# Optical flow and motion estimation

## Learning objective
Optical flow estimates apparent pixel motion between frames. It links spatial image structure with time and provides a foundation for tracking, stabilization and motion analysis.

## Concept and algorithm flow
The visual lesson is [Optical flow and motion estimation](../../site/visual-explainers/optical-flow-motion-estimation.html). Its diagram is stored in [docs/assets/diagrams/optical-flow-motion-estimation.svg](../assets/diagrams/optical-flow-motion-estimation.svg).

## 1. Brightness constancy
A classical assumption says a moving scene point keeps approximately the same brightness across nearby frames: I(x,y,t) ≈ I(x+uΔt,y+vΔt,t+Δt). Linearization yields the optical-flow constraint Ix·u + Iy·v + It = 0.

## 2. The aperture problem
One equation contains two unknown motion components u and v. A local patch or additional regularization is needed. Along a straight edge, motion parallel to the edge is poorly constrained.

## 3. Lucas–Kanade
Lucas–Kanade assumes approximately constant flow in a local window and solves a least-squares system from image gradients. Pyramidal LK handles larger displacements by estimating coarse-to-fine motion.

## 4. Dense flow
Farnebäck estimates motion for most pixels using polynomial expansion. Dense flow is visually rich but can be noisy in textureless areas, occlusions and motion boundaries.

## 5. Motion interpretation
Convert flow vectors to magnitude and angle, mask unreliable regions and separate camera motion from object motion. Validate with known synthetic translations and sequences containing occlusion and illumination changes.

## Mathematical foundation
`[ ΣIx²  ΣIxIy ; ΣIxIy  ΣIy² ] [u v]ᵀ = −[ΣIxIt ΣIyIt]ᵀ`

## Implementation sketch
```python
prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
next_gray = cv2.cvtColor(next_frame, cv2.COLOR_BGR2GRAY)
flow = cv2.calcOpticalFlowFarneback(
    prev_gray, next_gray, None, 0.5, 3, 15, 3, 5, 1.2, 0
)
```

## Worked sample data
See [`../assets/samples/optical-flow-vectors.csv`](../assets/samples/optical-flow-vectors.csv) — Synthetic near-uniform motion vectors for a known translation. The values are illustrative teaching fixtures, not measured benchmark results.

## Failure modes
Brightness changes, motion blur, rolling shutter, low texture, occlusion and large displacement violate assumptions. Flow is apparent image motion, not automatically true 3D object velocity.

## Worked sample data
See [`../assets/samples/optical-flow-vectors.csv`](../assets/samples/optical-flow-vectors.csv) — Synthetic near-uniform motion vectors for a known translation. The values are illustrative teaching fixtures, not measured benchmark results.

## Exercise
Generate a synthetic translating square and compare its known displacement with sparse Lucas–Kanade and dense Farnebäck flow.

## Validation checklist
- [ ] State input shape, dtype, color order and coordinate convention.
- [ ] Record algorithm parameters and software versions.
- [ ] Test at least one nominal case and two failure cases.
- [ ] Measure task-relevant output quality, latency and memory.
- [ ] Preserve a reproducible sample and expected behavior.
