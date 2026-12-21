# Video and Advanced Vision

## Video pipelines
A robust pipeline separates capture/decode, preprocessing, inference, postprocessing, tracking/event logic and output. Record frame timestamps and handle dropped frames, variable frame rate, camera reconnects and backpressure.

## Advanced domains
- OCR and document understanding: detection, recognition, layout and reading order.
- Pose and action recognition: spatial keypoints plus temporal modeling.
- 3D vision: camera geometry, depth, stereo, point clouds and multi-view reconstruction.
- NeRF and Gaussian Splatting: scene representation and novel-view synthesis.
- VLMs: connect visual encoders with language models for grounded multimodal tasks.

## Evaluation
Use task-specific quality metrics and measure end-to-end latency, dropped frames, throughput, memory and robustness across scenes. For 3D, document coordinate frame, scale ambiguity, camera poses and reconstruction metrics.

## Safety and privacy
Minimize retained video, restrict access, avoid unnecessary identity inference, document consent and legal constraints, and protect any sensitive frames or derived metadata.