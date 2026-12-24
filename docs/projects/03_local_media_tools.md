# Project 03 — Local image and video tool UI

> Status: implementation in progress
> Interface: loopback-only Python API with a locally served browser UI
> Data boundary: local CV remains on the workstation; selected AI analysis media is sent to OpenCode

![Local media tool flow](../assets/diagrams/local-media-tool-flow.svg)

## Goal

Expose image and video actions as UI-invokable local API tools while retaining
the OpenCode key on the Python server. The tool registry separates deterministic
local transforms, hosted vision analysis, and a configurable local model service
for genuine deblurring and semantic segmentation.

## Planned image and video tools

| Tool | Image behavior | Video behavior |
|---|---|---|
| `process` | Existing grayscale, blur, edges, threshold operations | Apply selected operation frame-by-frame |
| `enhance` | Existing global equalization / CLAHE luminance workflow | Apply enhancement frame-by-frame |
| `resize` | Bounded width/height resize with optional aspect preservation | Resize frames and encode derived video |
| `convert` | Convert supported raster output formats | Re-encode to a supported video container/codec |
| `deblur` | Delegate to configured local deblur model; unavailable otherwise | Delegate each selected frame to the local model adapter |
| `mask` | Delegate to configured semantic segmentation model; unavailable otherwise | Segment frames through the local model adapter |
| `tagify` | Vision-model tags | Bounded sampled-frame tags |
| `classify` | Vision-model labels | Bounded sampled-frame labels |
| `extract-date` | EXIF timestamps and model-estimated visible dates | ffprobe creation time when installed and model-estimated visible dates |

Date evidence remains separated into metadata and visible-content observations.
The vision result is an estimate and is not rewritten as authoritative file
metadata. Without ffprobe, video metadata date is reported as unavailable.

## Implementation steps and verification

1. **Define local API and tool contracts** → Use a standard-library loopback HTTP
   server, ephemeral per-process bearer token, strict Host/Origin checks, size
   limits, typed JSON results, and bounded orchestration admission. Test rejected
   origins, missing token, oversized/invalid requests, and tool routing.
2. **Implement deterministic CV tools** → Reuse package image operations and
   enhancement; keep source uploads in memory or temporary directories; bound
   image dimensions and video frames/duration. Test pixel shape, format,
   resize, frame counts, and input immutability.
3. **Add hosted analysis and local model adapters** → Reuse OpenCode vision
   analysis for tags, labels, and visible-date OCR; require explicit paid-use
   confirmation. Define a local-only model service contract for true deblur and
   semantic masks; return an explicit capability error when unset. Test sample
   adapter responses and unavailable behavior.
4. **Build and serve the UI** → Serve a same-origin UI from the local API, with
   tool selection, file input, options, previews, and downloads. Test the page
   contract and API routes; do not expose a CORS endpoint from GitHub Pages.
5. **Document, validate, and commit** → Update the project specification and
   visual, add tests and failure guidance, run pytest/Ruff/sensitive checks/site
   validation, inspect the staged tree, and commit the feature branch.

## Decisions — trade-off — impact

### Same-origin loopback UI and API

- **Decision:** Serve the UI from the local Python process bound to `127.0.0.1`;
  authenticate tool calls with a random token that exists only for that run.
- **Trade-off:** Users launch a local service and open its URL rather than
  clicking a public GitHub Pages UI; browser/mobile access is not implicit.
- **Impact:** The browser never receives the OpenCode key, remote sites cannot
  call a cross-origin API, and local transforms remain on-device.

### Local CV versus hosted analysis

- **Decision:** Pixel operations use existing OpenCV functionality locally;
  tag/classify/visible-date calls use OpenCode with explicit paid confirmation.
- **Trade-off:** Analysis requires network/provider availability and sends the
  chosen media to the configured provider.
- **Impact:** The API surfaces a clear privacy/cost boundary and works offline
  for deterministic transforms.

### True deblur and semantic masks require an adapter

- **Decision:** Do not substitute sharpening or a generated illustration for a
  real deblurred image or pixel-accurate segmentation mask. Define a local
  model-service adapter contract and fail explicitly until configured.
- **Trade-off:** Those two tools are capability-gated and require an additional
  local compatible inference service/model.
- **Impact:** The tool names retain truthful semantics and no weights or model
  dependencies are silently downloaded or committed.

### Bounded video transforms and analysis

- **Decision:** Reject media above configured byte/dimension/duration limits;
  process transforms frame-wise and send only a capped sample of frames to
  hosted analysis.
- **Trade-off:** Long/high-resolution video requires user-side trimming or
  downscaling.
- **Impact:** Predictable local memory/API load and explicit privacy scope.

## Deliberately out of scope

- Hosting the UI publicly, remote browser access, login/user accounts, CORS from
  the public GitHub Pages origin, or cloud storage.
- Automatic downloads of segmentation/deblur weights or claiming availability
  without a configured model.
- Claiming OCR-estimated dates are verified metadata.
- Audio transcription, face recognition, and content moderation.
