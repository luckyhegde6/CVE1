# Histogram equalization and CLAHE

## Learning objective
Histograms describe the distribution of pixel intensities. Equalization redistributes global intensity values; CLAHE performs local equalization while limiting contrast amplification.

## Concept and algorithm flow
The visual lesson is [Histogram equalization and CLAHE](../../site/visual-explainers/histogram-equalization-clahe.html). Its diagram is stored in [docs/assets/diagrams/histogram-equalization-clahe.svg](../assets/diagrams/histogram-equalization-clahe.svg).

## 1. Read the histogram
A grayscale histogram h(k) counts pixels with intensity k. Its normalized form p(k)=h(k)/(WH) estimates the probability of observing that intensity. A narrow occupied range often indicates low global contrast, but the histogram alone cannot tell whether the image is semantically useful.

## 2. Global histogram equalization
The cumulative distribution function is C(k)=Σᵢ₌₀ᵏ p(i). A lookup table maps each input intensity through the normalized CDF. This expands frequently occupied intensity ranges and can reveal detail, but it can also amplify noise or over-brighten some scenes.

## 3. CLAHE: local and clipped
CLAHE divides the image into tiles, clips each tile histogram at a configured limit, redistributes excess counts, equalizes each tile and interpolates between neighboring tile mappings. Tile size controls locality; clip limit controls amplification. It is not a universal replacement for global equalization.

## 4. OpenCV implementation
Use cv.equalizeHist on an 8-bit single-channel image. For CLAHE, create a CLAHE object with a clip limit and tile grid, then call apply. Convert color images to a luminance-like channel (for example Lab L*) before enhancement to avoid changing hue and saturation unintentionally.

## 5. Experiment and validation
Compare original, global equalization and CLAHE side by side. Record mean, standard deviation, histogram occupancy and downstream task metrics. Test noise, smooth gradients, backlighting and already high-contrast images.

## Mathematical foundation
`CDF(k) = Σᵢ₌₀ᵏ p(i)   ·   T(k) ≈ (L − 1) · C(k)`

## Implementation sketch
```python
gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
global_eq = cv2.equalizeHist(gray)
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
local_eq = clahe.apply(gray)
```

## Worked sample data
See [histogram-equalization.csv](../assets/samples/histogram-equalization.csv) — synthetic intensity counts and cumulative distribution for hand-checking the CDF. These values are illustrative teaching fixtures, not measured benchmark results.

## End-to-end project implementation
The [Project 01 — Low-Light Image Enhancement guide](../projects/01_low_light_image_enhancement.md) maps the algorithm to CVE1's Python package and CLI. It includes requirements, architecture, data flow, function mapping, mathematical derivation, pseudocode, commands, evaluation protocol, and failure modes.

## Failure modes
Global equalization can destroy local contrast or amplify noise. CLAHE may create tile boundaries, amplify texture and depend strongly on tile size and clip limit. Enhancement should be judged by task performance, not appearance alone.

## Exercise
Sweep CLAHE clipLimit values 1, 2, 4 and tile grids (4×4), (8×8), (16×16). Plot histograms and compare a fixed downstream thresholding task.

## Validation checklist
- [ ] State input shape, dtype, color order and coordinate convention.
- [ ] Record algorithm parameters and software versions.
- [ ] Test at least one nominal case and two failure cases.
- [ ] Measure task-relevant output quality, latency and memory.
- [ ] Preserve a reproducible sample and expected behavior.
