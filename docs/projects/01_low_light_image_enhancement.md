# Project 01 — Low-Light Image Enhancement

> Status: verified with deterministic synthetic evidence (EXP-001)
> Track: classical computer vision · image enhancement · OpenCV  
> Primary output: color-preserving enhancement pipeline with a reproducible CLI

## 1. Problem and real-world motivation

Images captured in dim indoor scenes, parking areas, warehouses, or at dusk can
have compressed luminance ranges. This makes edges, texture, labels, and object
boundaries harder to inspect. This project compares:

1. **Global histogram equalization** — remaps a grayscale/luminance distribution
   using its cumulative distribution function.
2. **CLAHE** — performs contrast-limited adaptive equalization over contextual
   tiles and interpolates between them to reduce tile boundaries.

The objective is not to claim that contrast enhancement reconstructs missing
photons or recovers true scene radiance. It improves display contrast and may
also amplify sensor noise. We preserve chroma by applying the transform to the
L channel in CIE LAB rather than independently equalizing B, G, and R.

### Practical application examples

- Warehouse/parking-lot image review before manual inspection.
- Improving visibility of labels and edges in dim document/product images.
- Preprocessing for a downstream detector, followed by a separate evaluation
  to determine whether enhancement actually improves detection.

## 2. Requirements and acceptance criteria

### Functional requirements

- Accept a readable grayscale or 3-channel BGR image.
- Support `global` and `clahe` enhancement methods.
- For BGR inputs, transform luminance while retaining the original chroma
  channels.
- Expose CLAHE clip limit and tile-grid dimensions as configuration.
- Preserve image height, width, and uint8 output representation.
- Fail clearly for unreadable inputs, invalid settings, or failed output writes.

### Non-functional requirements

- Deterministic output for fixed input and parameters.
- No network access or external model download.
- Keep the OpenCV dependency already used by CVE1; no new runtime dependency.
- Keep source images unchanged and write results to a separate output path.
- Record selected method and parameters so experiments can be reproduced.

### Acceptance criteria

- Output dimensions match the input dimensions.
- Output dtype is uint8 and pixel values remain in [0, 255].
- Grayscale input remains single-channel; BGR input remains three-channel.
- Color input's chroma channels are not independently equalized.
- Invalid method/clip/tile settings fail with actionable messages.
- Tests cover both enhancement methods and malformed inputs.

## 3. System architecture

```mermaid
flowchart TD
    A[Input image path] --> B[Image loader]
    B --> C{Grayscale or BGR?}
    C -->|Grayscale| D[Intensity plane]
    C -->|BGR| E[BGR to LAB]
    E --> F[Extract L channel]
    D --> G{Enhancement method}
    F --> G
    G -->|Global| H[Histogram + CDF LUT]
    G -->|CLAHE| I[Tile histograms + clipping]
    H --> J[Enhanced intensity]
    I --> J
    J --> K{Original color?}
    K -->|No| L[Grayscale result]
    K -->|Yes| M[Replace LAB L channel]
    M --> N[LAB to BGR]
    L --> O[Output writer]
    N --> O
```

### Data flow

| Stage | Input | Operation | Output |
|---|---|---|---|
| Load | path | `cv2.imread` | uint8 image |
| Validate | image | shape/channel checks | valid grayscale/BGR |
| Color transform | BGR | BGR → LAB | L, A, B planes |
| Enhance | L plane | global HE or CLAHE | enhanced L |
| Reconstruct | enhanced L + A/B | LAB → BGR | color result |
| Save | result + path | `cv2.imwrite` | encoded image |

## 4. Functional mapping

| Function / operation | Responsibility | Why it exists |
|---|---|---|
| `load_image` | Decode and validate input | Reject missing/corrupt files |
| `cv2.cvtColor(BGR, LAB)` | Separate lightness/chroma | Avoid per-channel RGB color shifts |
| `equalize_histogram` | Global equalization | Baseline contrast remapping |
| `apply_clahe` | Local contrast enhancement | Improve local detail under uneven illumination |
| `cv2.cvtColor(LAB, BGR)` | Reconstruct color | Return to OpenCV's BGR convention |
| `save_image` | Persist output | Produce a reproducible artifact |
| `enhance_luminance` | Coordinate method selection and color handling | Reusable project-level operation |
| CLI `main` | Parse parameters and report errors | Keep file I/O out of the processing function |

Existing lower-level helpers in `src/cve1/processing.py` provide grayscale
histogram equalization and CLAHE. The new `src/cve1/enhancement.py` module wraps
them in a color-preserving application workflow.

## 5. Mathematical foundation

For an 8-bit grayscale/luminance image, let (r_k) be the number of pixels at
intensity (k), and (N) the total number of pixels. The normalized histogram is:

[
p(k) = \frac{r_k}{N}, \quad k \in \{0, \ldots, 255\}
]

The cumulative distribution function is:

[
C(k) = \sum_{j=0}^{k} p(j)
]

A common discrete equalization mapping is:

[
T(k) = \operatorname{round}(255 \cdot C(k))
]

Implementations may account for the first nonzero CDF value so that a constant
or narrow intensity range is handled appropriately. OpenCV's
`equalizeHist` owns that implementation detail.

CLAHE divides the image into tiles, computes a local histogram for each tile,
clips bins above a configured limit, redistributes clipped counts, computes a
local mapping, and interpolates mappings for pixels near tile boundaries.
`clipLimit` controls contrast amplification; `tileGridSize` controls local
context size.

## 6. Algorithm pseudocode

```text
function enhance(image, method, clip_limit, tile_grid):
    validate image is uint8 grayscale or BGR

    if image is BGR:
        lab = convert BGR -> LAB
        luminance = lab.L
    else:
        luminance = image

    if method == "global":
        enhanced = histogram_equalize(luminance)
    else if method == "clahe":
        enhanced = CLAHE(clip_limit, tile_grid).apply(luminance)
    else:
        raise unsupported method

    if image is BGR:
        lab.L = enhanced
        return convert LAB -> BGR
    return enhanced
```

## 7. Implementation

### Repository mapping

- Processing API: `src/cve1/enhancement.py`
- CLI: `scripts/enhance_image.py`
- Tests: `tests/test_enhancement.py`
- Reusable primitives: `src/cve1/processing.py`
- Image I/O: `src/cve1/image_io.py`

### Run it

Install the project in editable mode, then run:

```powershell
python -m pip install -e ".[dev]"
python scripts/enhance_image.py --input data/raw/low_light.jpg --output outputs/low_light_clahe.png --method clahe --clip-limit 2.0 --tile-grid 8 8
python scripts/enhance_image.py --input data/raw/low_light.jpg --output outputs/low_light_global.png --method global
pytest -q
ruff check .
```

A deterministic, self-authored synthetic low-light fixture is included for
reproducible evidence (`docs/assets/samples/low-light-synthetic.png`, seed
`20261226`, 320×240). Regenerate and evaluate it with:

```powershell
python scripts/generate_low_light_sample.py
python scripts/evaluate_enhancement.py
```

No external image is downloaded; the CLI also accepts any user-provided local
image and creates the output directory.

### Execution sequence

1. Decode and validate the input with `load_image`.
2. For BGR, convert to LAB and isolate L; for grayscale, use the image directly.
3. Dispatch to global equalization or CLAHE.
4. For BGR, replace L and convert LAB back to BGR.
5. Persist with `save_image`; report method and output shape.

## 8. Evaluation protocol

Use a small, documented set of images with permission/license to use them.
Record the original image and each output with identical display scaling.

- **Visual:** visibility of dark-region texture, clipping, halos, and color shift.
- **Histogram:** intensity occupancy, dynamic range, and distribution changes.
- **Noise:** inspect flat dark regions; enhancement can amplify sensor noise.
- **Downstream:** if used before detection/OCR, compare the downstream metric on
  original and enhanced images with the same model and thresholds.
- **Runtime:** measure per-image latency at fixed resolution and hardware.

Do not treat a wider histogram as proof of better image quality. PSNR/SSIM need
a suitable reference image; do not report them for unpaired real photographs.

### Recorded comparison (synthetic fixture, seed 20261226)

![Luminance histograms](assets/samples/low-light-histograms.svg)

| Method | Before / after | L mean | p95−p05 | Occupied bins | Flat noise std | Noise × original | Clipped % | Mean |ΔA/B| | Median runtime |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | [input](assets/samples/low-light-synthetic.png) | 40.872 | 43.0 | 64 | 3.489 | 1.000 | 0.000 | 0.000 | 0.031 ms |
| Global HE | [global](assets/samples/low-light-global.png) | 130.383 | 228.0 | 111 | 17.634 | 5.054 | 0.138 | 0.091 | 2.892 ms |
| CLAHE (2.0, 8×8) | [clahe](assets/samples/low-light-clahe.png) | 60.012 | 76.0 | 119 | 8.688 | 2.490 | 0.000 | 0.160 | 3.379 ms |

Full measurements and the 9-point CLAHE parameter sweep are in
[low-light-evaluation.json](assets/samples/low-light-evaluation.json).
Measurements are descriptive statistics on a synthetic fixture, not perceptual
quality scores or claims about real photographs.

**Interpretation:** Global equalization stretches the compressed luminance
range from 43 to 228 levels, but amplifies flat-region noise 5.05× and clips
0.138% of pixels — classic over-enhancement. CLAHE at clip limit 2.0 raises the
range to 76 while amplifying noise 2.49× and clipping no pixels. Across the
sweep, increasing `clip_limit` from 1.0 to 4.0 raises flat noise from ~5.8 to
~13.1–13.4 (with the 4×4 grid gaining more local range than 16×16 at the same
clip limit). Chroma drift stays below 0.2 LAB units because only L is
transformed. Use conservative CLAHE settings when sensor noise is visible, and
skip enhancement if a flat-region noise check fails the inspection requirement.

## 9. Failure modes and mitigations

| Failure | Cause | Mitigation |
|---|---|---|
| Grain becomes prominent | Noise is amplified with local contrast | Denoise only as a separately measured stage; tune clip limit |
| Flat regions become harsh | Excessive global remapping | Prefer conservative CLAHE settings or skip enhancement |
| Color cast | Equalizing B/G/R independently | Transform luminance only in LAB |
| Tile boundaries | Too little contextual interpolation | Use CLAHE interpolation; tune tile grid |
| Washed highlights | Global remapping stretches already bright regions | Inspect clipping and compare methods |
| Unreadable file | Decoder returns `None` | Validate immediately and report path |
| Unsupported bit depth | OpenCV equalizeHist expects 8-bit single-channel | Reject or design a separate high-bit-depth path |

## 10. Reference implementations and further reading

These references inform the project design; CVE1's implementation is original
and must be tested independently.

- [GeeksforGeeks — OpenCV Python tutorial](https://www.geeksforgeeks.org/python/opencv-python-tutorial/)
  covers image enhancement, histogram equalization, thresholding, contours,
  feature analysis, and practical OpenCV operations.
- [GeeksforGeeks — Automatic color correction with OpenCV](https://www.geeksforgeeks.org/computer-vision/automatic-color-correction-with-opencv-and-python/)
  demonstrates grayscale conversion followed by histogram equalization.
- [DataCamp — OpenCV tutorial](https://www.datacamp.com/tutorial/opencv-tutorial)
  explains image loading, color conversion, image processing, and video
  processing as an end-to-end OpenCV workflow.
- [OpenCV — Histogram Equalization](https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html)
  is the official reference for global equalization and CLAHE.
- [OpenCV — Color conversions](https://docs.opencv.org/4.x/d8/d01/group__imgproc__color__conversions.html)
  documents BGR/LAB conversion codes and channel semantics.

## 11. CVE1 navigation

- [Visual explainer — Histogram Equalization and CLAHE](../visual_lessons/histogram_equalization_clahe.md)
- [Project TODO](../../TODO.md)
- [Experiment journal](../experiments.md) (EXP-001)
- [Evaluation measurements](assets/samples/low-light-evaluation.json)
- [Learning portal](https://luckyhegde6.github.io/CVE1/)
