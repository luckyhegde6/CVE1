# Development Environment Setup

## Known workstation details

| Item | Current value | Verification |
|---|---|---|
| OS | Windows 11 | User-provided |
| GPU | NVIDIA GeForce GTX 1650 | Verify exact device |
| GPU VRAM | Unknown | `nvidia-smi` |
| NVIDIA driver | Unknown | `nvidia-smi` |
| Python | 3.13 target | `py --list` |
| CPU / RAM | Unknown | Windows system information |

## Verify prerequisites

```powershell
nvidia-smi
py --list
py -3.13 --version
git --version
```

## Create the virtual environment

Run from the repository root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

If PowerShell blocks activation for the current process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Install PyTorch separately

Use the official [PyTorch Start Locally selector](https://pytorch.org/get-started/locally/) and choose Windows, Pip, Python and a CUDA build compatible with the installed NVIDIA driver and GTX 1650. Do not copy a stale CUDA command from an old tutorial.

The CUDA version shown by `nvidia-smi` is the driver's maximum supported CUDA version, not proof that the CUDA Toolkit is installed. PyTorch wheels bundle the runtime components they need.

After installation:

```powershell
python scripts/verify_environment.py --require-torch
```

A successful GPU check should report CUDA available and identify the GTX 1650. If unavailable, capture the complete output before changing drivers or installing multiple CUDA versions. CPU-only PyTorch is a temporary fallback.

## VS Code
1. Open the repository folder.
2. Install Microsoft Python and Jupyter extensions.
3. Run **Python: Select Interpreter**.
4. Select `.venv\Scripts\python.exe`.
5. Confirm the integrated terminal uses the same interpreter.

## Verify
```powershell
python scripts/verify_environment.py
python -m pytest
python -m ruff check .
```

## Hygiene
Do not commit virtual environments, private datasets, model checkpoints, credentials or generated outputs. Keep one venv per repository. If a future dependency lacks Python 3.13 wheels, isolate that experiment in Python 3.12 rather than silently changing the main environment.
