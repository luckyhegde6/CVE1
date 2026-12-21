# Failure Modes and Troubleshooting

| Symptom | Likely cause | Response |
|---|---|---|
| `py -3.13` cannot find Python | Python not installed or launcher registration missing | Inspect `py --list`; install from python.org |
| venv activation blocked | PowerShell execution policy | Use process-scoped bypass from setup guide |
| `cv2` import fails | Wrong interpreter or incomplete install | Check VS Code interpreter and reinstall in active venv |
| Image cannot be loaded | Wrong path, unsupported file or unreadable file | Check path; use explicit error |
| Image cannot be saved | Unsupported extension or missing directory | Use supported extension; create output parent |
| CUDA unavailable | CPU wheel or incompatible driver/build | Inspect `nvidia-smi`, PyTorch version and official selector |
| CUDA out of memory | Model, resolution or batch too large | Reduce batch/resolution or use smaller model |
| No Python 3.13 wheel | Dependency has not published compatible binaries | Verify official support; isolate Python 3.12 if justified |

## Data integrity
- Never delete or overwrite raw data to work around a processing error.
- Do not repeatedly install CUDA toolkits without diagnosing driver and wheel compatibility.
- Capture complete tracebacks and package versions before changing dependencies.
- Verify device placement; GPU utilization alone does not prove a specific operation used CUDA.
