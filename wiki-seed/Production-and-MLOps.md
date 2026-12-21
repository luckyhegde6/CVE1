# Production Computer Vision and MLOps

## Model lifecycle
Track source, dataset version, training config, code commit, weights, preprocessing, class map, metrics and evaluation environment. Package model artifacts with explicit version metadata.

## Optimization
- Quantization reduces numeric precision and may trade accuracy for speed/memory.
- Pruning removes parameters or structures; actual speedups depend on runtime/hardware support.
- ONNX enables portable graph exchange; validate operator coverage and numerical parity.
- TensorRT and OpenVINO optimize for supported NVIDIA and Intel targets respectively.

## Serving
A FastAPI service should validate inputs, bound payload sizes, handle timeouts, expose health/readiness endpoints and log structured request metadata without leaking sensitive content. Docker makes runtime dependencies more reproducible.

## Benchmarking
Measure warm-up, steady-state latency (p50/p95), throughput, peak memory, batch size, resolution, power/thermal state and hardware/software versions. Distinguish preprocessing, inference and postprocessing.

## Monitoring
Watch input drift, confidence distributions, error rates, latency, resource usage and model quality where labels become available. Define rollback and model replacement procedures.

## Deployment checklist
- Reproducible artifact and config.
- Numerical parity test after export/quantization.
- Load and edge-case tests.
- Security/privacy review.
- Hardware benchmark and resource budget.
- Monitoring, versioning and rollback plan.