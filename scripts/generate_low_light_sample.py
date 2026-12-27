"""Generate a deterministic, self-authored synthetic low-light test image.

The fixture is designed for reproducible enhancement experiments: it combines a
dim illumination gradient, fine texture, thin stripes, a label-like region, and
a flat dark patch for measuring noise amplification. No external image or
dataset is downloaded or required.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

SEED = 20261226
WIDTH = 320
HEIGHT = 240
NOISE_SIGMA = 3.5
FLAT_ROI = (15, 15, 65, 65)  # x0, y0, x1, y1 (flat dark patch)


def build_low_light_image(*, seed: int = SEED) -> np.ndarray:
    """Return a deterministic uint8 BGR synthetic low-light image."""
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    illumination = 34.0 + 42.0 * (xx / WIDTH) + 12.0 * np.sin(2 * np.pi * yy / HEIGHT)
    base = np.stack([illumination] * 3, axis=-1)

    # Uneven color cast, as in mixed indoor lighting.
    base *= np.array([0.92, 1.0, 1.12], dtype=np.float64)

    # Checkerboard texture to expose local contrast and tile artifacts.
    x0, y0, x1, y1 = 180, 55, 270, 145
    squares = ((xx[y0:y1, x0:x1] // 9) + (yy[y0:y1, x0:x1] // 9)) % 2
    base[y0:y1, x0:x1, :] = np.where(squares[..., None] == 0, 32.0, 86.0)

    # Thin high-frequency stripes that global equalization can wash out.
    sx0, sy0, sx1, sy1 = 85, 160, 150, 215
    stripe = ((xx[sy0:sy1, sx0:sx1] // 2) % 2).astype(np.float64)
    base[sy0:sy1, sx0:sx1, :] = 28.0 + stripe[..., None] * 58.0

    # Label-like bright border and text bars for detail inspection.
    lx0, ly0, lx1, ly1 = 195, 165, 285, 205
    base[ly0:ly1, lx0:lx1, :] = 40.0
    base[ly0 : ly0 + 2, lx0:lx1, :] = 95.0
    base[ly1 - 2 : ly1, lx0:lx1, :] = 95.0
    base[ly0:ly1, lx0 : lx0 + 2, :] = 95.0
    base[ly0:ly1, lx1 - 2 : lx1, :] = 95.0
    for row in range(ly0 + 8, ly1 - 6, 10):
        base[row : row + 3, lx0 + 8 : lx0 + 60, :] = 88.0

    # Flat dark patch with no structure: used to measure noise amplification.
    fx0, fy0, fx1, fy1 = FLAT_ROI
    base[fy0:fy1, fx0:fx1, :] = 30.0

    # Compress dynamic range and add independent sensor-like Gaussian noise.
    dim = np.clip(base * 0.58 + 8.0, 0.0, 255.0)
    rng = np.random.default_rng(seed)
    noisy = dim + rng.normal(0.0, NOISE_SIGMA, size=dim.shape)
    return np.clip(np.rint(noisy), 0, 255).astype(np.uint8)


def main() -> int:
    """Write the synthetic low-light sample to disk."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("docs/assets/samples/low-light-synthetic.png"),
    )
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    image = build_low_light_image(seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    written = cv2.imwrite(str(args.output), image)
    if not (written[0] if isinstance(written, tuple) else written):
        raise OSError(f"Could not write synthetic sample: {args.output}")
    print(f"Wrote {args.output} ({image.shape[1]}x{image.shape[0]}, seed={args.seed})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
