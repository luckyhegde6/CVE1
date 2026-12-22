# Environment Setup

## Target baseline

- OS: Windows 11
- Python: 3.13
- Core: NumPy, OpenCV, Pillow
- Development: VS Code, Git, pytest, Ruff
- DL: PyTorch, installed separately after checking driver and platform compatibility
- GPU: NVIDIA GTX 1650; exact VRAM, driver and CUDA support must be measured on the machine.

## Create environment

```powershell
git clone https://github.com/luckyhegde6/CVE1.git
cd CVE1
git checkout main
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python scripts/verify_environment.py
python -m pytest
python -m ruff check .
```

## GPU inventory

```powershell
nvidia-smi
python -c "import torch; print('torch', torch.__version__); print('cuda build', torch.version.cuda); print('available', torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU only')"
```

The CUDA version displayed by `nvidia-smi` is the maximum CUDA compatibility level advertised by the installed driver; it is not proof that the CUDA Toolkit is installed. PyTorch wheels bundle the CUDA runtime they need. Select the install command from the official PyTorch selector after checking the driver and supported Python version.

## Verification policy

Capture full command output and package versions. Do not claim GPU acceleration merely because an NVIDIA GPU is present. CPU-first tests should remain usable when CUDA is unavailable.