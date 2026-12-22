"""Run color-preserving low-light image enhancement from the command line."""

import argparse
from pathlib import Path

from cve1.enhancement import enhance_luminance
from cve1.image_io import load_image, save_image


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Enhance image luminance using global HE or CLAHE."
    )
    parser.add_argument("--input", required=True, type=Path, help="Input image path.")
    parser.add_argument(
        "--output", required=True, type=Path, help="Output image path."
    )
    parser.add_argument(
        "--method", choices=("global", "clahe"), default="clahe",
        help="Enhancement method (default: clahe).",
    )
    parser.add_argument(
        "--clip-limit", type=float, default=2.0,
        help="CLAHE contrast clip limit (default: 2.0).",
    )
    parser.add_argument(
        "--tile-grid", type=int, nargs=2, metavar=("WIDTH", "HEIGHT"),
        default=(8, 8), help="CLAHE tile grid dimensions (default: 8 8).",
    )
    return parser


def main() -> int:
    """Execute the enhancement pipeline and return a process exit code."""
    args = build_parser().parse_args()
    try:
        source = load_image(args.input)
        result = enhance_luminance(
            source,
            method=args.method,
            clip_limit=args.clip_limit,
            tile_grid_size=tuple(args.tile_grid),
        )
        destination = save_image(args.output, result)
    except (FileNotFoundError, OSError, ValueError) as exc:
        print(f"cve1-enhance: error: {exc}")
        return 2

    print(
        f"Enhanced {args.input} -> {destination} "
        f"(method={args.method}, shape={result.shape})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
