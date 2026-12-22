# Project 01 — Low-Light Image Enhancement

> Status: implementation in progress  
> Track: classical computer vision · image enhancement · OpenCV  
> Primary output: a color-preserving enhancement pipeline with a reproducible CLI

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
- Log/print selected method and parameters so experiments can be reproduced.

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
| `cv2.imread` | Decode input | Validate file content, not just extension |
| `cv2.cvtColor(BGR, LAB)` | Separate lightness/chroma | Avoid per-channel RGB color shifts |
| `cv2.equalizeHist` | Global equalization | Baseline contrast remapping |
| `cv2.createCLAHE` / `apply` | Local contrast enhancement | Improve local detail under uneven illumination |
| `cv2.cvtColor(LAB, BGR)` | Reconstruct color | Return to OpenCV's BGR convention |
| `cv2.imwrite` | Persist output | Produce a reproducible artifact |

Existing lower-level helpers in `src/cve1/processing.py` provide grayscale
histogram equalization and CLAHE. This project wraps the concepts in a
color-preserving application workflow; it does not replace those primitives.

## 5. Mathematical foundation

For an 8-bit grayscale/luminance image, let (r_k) be the number of pixels at
intensity (k), and (N) the total number of pixels. The normalized histogram
is:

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
        enhanced_luminance = histogram_equalize(luminance)
    else if method == "clahe":
        clahe = create_CLAHE(clip_limit, tile_grid)
        enhanced_luminance = clahe.apply(luminance)
    else:
        raise unsupported method

    if image is BGR:
        lab.L = enhanced_luminance
        return convert LAB -> BGR
    return enhanced_luminance
```

## 7. Implementation sequence

1. Implement a pure enhancement function with explicit input validation.
2. Keep color conversion and luminance mapping separate from file I/O.
3. Add a thin CLI for input, output, method, and CLAHE parameters.
4. Add unit tests using generated arrays (no downloaded sample assets required).
5. Run the CLI against a locally supplied low-light image.
6. Save original, global-equalized, and CLAHE outputs plus histograms under
   `outputs/` for local inspection; commit only small licensed teaching assets.
7. Record environment, image provenance, parameters, timing, and observations.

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

## 9. Failure modes and mitigations

| Failure | Cause | Mitigation |
|---|---|---|
| Grain becomes prominent | Noise is amplified with local contrast | Denoise only as a separately measured stage; tune clip limit |
| Flat regions become harsh | Excessive global remapping | Prefer conservative CLAHE settings or skip enhancement |
| Color cast | Equalizing B/G/R independently | Transform luminance only in LAB |
| Tile boundaries | Too little contextual interpolation | Use CLAHE implementation interpolation; tune tile grid |
| Washed highlights | Global remapping stretches already bright regions | Inspect clipping and compare methods |
| Unreadable file | Decoder returns `None` | Validate immediately and report path |
| Unsupported bit depth | OpenCV equalizeHist expects 8-bit single-channel | Explicitly reject or add a separately designed high-bit-depth path |

## 10. Reference implementations and further reading

These references inform the project design; CVE1's implementation is original
and should be tested independently.

- [GeeksforGeeks — OpenCV Python tutorial](https://www.geeksforgeeks.org/python/opencv-python-tutorial/)
  covers image enhancement, histogram equalization, thresholding, contours,
  feature analysis, and practical OpenCV operations.
- [GeeksforGeeks — Automatic color correction with OpenCV](https://www.geeksforgeeks.org/computer-vision/automatic-color-correction-with-opencv-and-python/)
  demonstrates the grayscale → histogram equalization workflow and provides a
  practical starting point for contrast enhancement.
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
- [Experiment journal](../experiments.md)
- [Learning portal](https://luckyhegde6.github.io/CVE1/)
