# Troubleshooting

## Python and virtual environments
- Confirm interpreter: `python --version` and `Get-Command python`.
- Activate: `.\.venv\Scripts\Activate.ps1`.
- If PowerShell blocks activation, inspect execution policy before changing it; use `Set-ExecutionPolicy -Scope Process Bypass` only for the current session when appropriate.

## OpenCV and image IO
- Verify import: `python -c "import cv2; print(cv2.__version__)"`.
- Check path existence, file extension, permissions and whether `cv2.imread` returned None.
- OpenCV uses BGR by default; convert before displaying in RGB-oriented tools.

## PyTorch and CUDA
- Run `nvidia-smi` and inspect driver version.
- Check `torch.version.cuda` and `torch.cuda.is_available()`.
- A missing CUDA Toolkit does not necessarily prevent use of a CUDA-enabled PyTorch wheel.
- Driver compatibility, wheel support, Python version and GPU architecture all matter.
- Use CPU mode as a valid baseline; GTX 1650 VRAM may constrain batch size and model size.

## Memory and performance
- Reduce batch size or input resolution only after recording baseline.
- Measure warm-up separately from steady-state latency.
- Distinguish throughput from single-request latency.
- Record CPU/GPU utilization and peak memory; do not infer performance from a single frame.

## Reproducibility
- Capture exact commands, dependency versions, config and random seed.
- Preserve the original input and verify processed outputs independently.