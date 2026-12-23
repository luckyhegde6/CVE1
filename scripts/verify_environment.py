"""Report active Python, OpenCV, NumPy and optional PyTorch environment."""

from __future__ import annotations

import argparse
import platform
import sys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--require-torch",
        action="store_true",
        help="fail if PyTorch with CUDA is unavailable",
    )
    args = parser.parse_args()
    print(f"Python: {sys.version.split()[0]}")
    print(f"Executable: {sys.executable}")
    print(f"Platform: {platform.platform()}")

    try:
        import cv2
        import numpy as np
        print(f"OpenCV: {cv2.__version__}")
        print(f"NumPy: {np.__version__}")
    except ImportError as error:
        print(f"Base dependency import failed: {error}")
        return 1

    try:
        import torch  # pyright: ignore[reportMissingImports]
    except ImportError:
        print("PyTorch: not installed (optional at this stage)")
        return 1 if args.require_torch else 0

    print(f"PyTorch: {torch.__version__}")
    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        device = torch.cuda.get_device_properties(0)
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        print(f"GPU memory: {device.total_memory / (1024**3):.2f} GiB")
        sample = torch.ones((256, 256), device="cuda")
        result = sample @ sample
        print(f"CUDA smoke test: passed; result shape={tuple(result.shape)}")
    elif args.require_torch:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
