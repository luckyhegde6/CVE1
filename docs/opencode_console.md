# OpenCode Console API from a local Python client

CVE1 includes an optional local CLI for discovering models and calling OpenCode
Console APIs. The Python client uses HTTP directly; OpenCode's `@opencode/ai-sdk-provider`
is a TypeScript AI SDK package and is not a Python dependency.

## Important distinction: free models and external clients

The free-model list can change. Query the Console model list and check its live
`cost` metadata rather than keeping model names in code. The CLI labels models
as free only when every price exposed by the catalog is explicitly zero. Missing
or incomplete prices are not treated as free.

OpenCode's [inference documentation](https://opencode.ai/docs/console/api/inference/)
states that free-tier chat models are available from within OpenCode only;
external clients receive HTTP 403, even with an API key. To use one locally in
OpenCode, follow the [free models guide](https://opencode.ai/docs/console/models/#free-models)
and run a command such as:

```powershell
opencode run -m opencode/<model-id> "Describe a simple image-processing pipeline"
```

The CVE1 Python client lists the currently available models and explains this
restriction; it does not pretend an external Python request can bypass it.
Paid models and models on connected providers can be used through the API. Check
their prices and workspace policy before sending requests.

## Setup

Use an OpenCode Console personal API key or an appropriately scoped service
account key. Set it in the current shell; do not put it in source, shell history,
or a committed file.

```powershell
$env:OPENCODE_API_KEY = "your-opencode-api-key"
python -m pip install -e .
```

List the models available to that Console account:

```powershell
python -m cve1.cli models
python -m cve1.cli models --free
python -m cve1.cli models --images
```

Model listing and execution use the authenticated Console model catalog at
`GET https://opencode.ai/console/api/v1/models`. For a free model, prefer the
OpenCode CLI as described above. For paid/connected-provider requests, the CLI
requires explicit `--allow-paid` confirmation because it cannot know your
workspace budget or provider billing policy.

## Text and local media analysis

```powershell
python -m cve1.cli ask provider/model "Explain the edges in this scene" --allow-paid
python -m cve1.cli analyze-image provider/model input.png "Describe visible objects" --allow-paid
python -m cve1.cli analyze-video provider/model input.mp4 "Summarize the scene" --max-frames 8 --allow-paid
```

The video command samples at most 16 frames locally (8 by default), encodes
them as JPEG, and sends those frames to an image-capable model. It does not send
the whole video file. Image inputs are capped at 20 MiB each. The user's source
files are read-only.

## Image and video generation

Image and video generation call the provider-native API family; check the
selected model's provider and API documentation before choosing a family.
Generated files go under `outputs/`, and an existing destination is never
overwritten.

```powershell
python -m cve1.cli generate-image provider/model outputs/lens.png "A geometric lens diagram" --provider openai --allow-paid
python -m cve1.cli generate-video provider/model outputs/lab.mp4 "A camera moving across a lab" --duration 6 --allow-paid
```

The current image command supports the OpenAI Images, Google Gemini, xAI,
MiniMax, and OpenRouter API shapes. Video generation currently uses the xAI
asynchronous job API: it creates a job, polls until complete, then downloads
the short-lived result URL. It times out rather than polling indefinitely.
Provider-native payloads and available model IDs change; generation is not a
universal cross-provider protocol.

## Local browser tool UI

Start the loopback-only media UI:

```powershell
python -m cve1.cli local-tools --host 127.0.0.1 --port 8765 --workers 4 --queue-capacity 16
```

Open the printed `http://127.0.0.1:8765/` URL. The UI and API share an origin
and use an ephemeral per-process token. Do not proxy this service to a public
interface. The UI lists supported image/video operations:

- `process`: grayscale, blur, edges, or threshold.
- `enhance`: global histogram equalization or CLAHE.
- `resize` and `convert`: local format/dimension changes.
- `deblur` and `mask`: true restoration/segmentation through a separate local
  model adapter. Configure its loopback base URL with
  `CVE1_MEDIA_MODEL_URL`; otherwise these operations return a capability error.
- `tagify`, `classify`, and `extract-date`: OpenCode vision analysis. The model
  must accept image input and the UI asks for confirmation before paid/unknown
  models. OpenCode free chat models are not available to external clients, so
  use a paid/connected model here or invoke free models through `opencode run`.

`extract-date` returns EXIF/ffprobe creation time separately from dates
estimated from visible content. The optional video metadata path requires
`ffprobe` on `PATH`; visible-date extraction is an AI estimate, not a verified
metadata value.

### Local model adapter contract

The configured adapter is an HTTP service on `127.0.0.1`, `localhost`, or
`::1`. CVE1 sends `POST /v1/deblur` or `POST /v1/mask` with JSON containing
`image_base64`, `mime_type`, and `options`. Deblur responds with `image_base64`
and `mime_type`; semantic mask responds with `mask_base64` and `mime_type:
"image/png"`. The adapter receives only media selected by the local user; the
OpenCode API key is never forwarded. An adapter must be explicitly configured;
CVE1 does not download model weights.

## Data, cost, and errors

- The API key is read from `OPENCODE_API_KEY` and sent only to HTTPS requests
  under `opencode.ai`. The video result download is unauthenticated and accepts
  only the documented `vidgen.x.ai` host.
- Prompts and selected local image/frame bytes leave the workstation and are
  sent to OpenCode and the configured model provider. Do not analyze sensitive
  media unless your provider/workspace policy permits it.
- Free status and prices are live catalog metadata, not a promise of availability.
  `--allow-paid` is a cost confirmation, not a budget cap.
- HTTP, malformed response, unsupported protocol, and video job errors are
  reported to the terminal. No live request is needed for the offline tests.

## Protocol references

- [Free models](https://opencode.ai/docs/console/models/#free-models)
- [Connected provider API](https://opencode.ai/docs/console/api/providers/)
- [Image API](https://opencode.ai/docs/console/api/images/)
- [Video API](https://opencode.ai/docs/console/api/videos/)
- [AI SDK provider](https://opencode.ai/docs/console/api/ai-sdk/)

The AI SDK guide remains useful for TypeScript applications. The Python client
uses the corresponding documented HTTP protocols and model catalog metadata.
Connected provider models use the Console `/inference/custom/<connection>/...`
base URL and the route for the model's declared protocol.
