"""Command-line interface for the CVE1 starter playground."""

import argparse
from collections.abc import Sequence

from cve1.image_io import image_metadata, load_image, save_image
from cve1.processing import binary_threshold, canny_edges, gaussian_blur, to_grayscale


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(prog="cve1", description="OpenCV Image Playground")
    subparsers = parser.add_subparsers(dest="command", required=True)
    info = subparsers.add_parser("info", help="show image dimensions and properties")
    info.add_argument("input")

    for command in ("gray", "blur", "edges", "threshold"):
        operation = subparsers.add_parser(command, help=f"run {command} operation")
        operation.add_argument("input")
        operation.add_argument("--output", required=True)
        if command == "blur":
            operation.add_argument("--kernel", type=int, default=5)
        elif command == "threshold":
            operation.add_argument("--value", type=float, default=127)
        elif command == "edges":
            operation.add_argument("--threshold1", type=float, default=100)
            operation.add_argument("--threshold2", type=float, default=200)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        image = load_image(args.input)
        if args.command == "info":
            for key, value in image_metadata(image).items():
                print(f"{key}: {value}")
            return 0
        if args.command == "gray":
            result = to_grayscale(image)
        elif args.command == "blur":
            result = gaussian_blur(image, args.kernel)
        elif args.command == "edges":
            result = canny_edges(image, args.threshold1, args.threshold2)
        elif args.command == "threshold":
            result = binary_threshold(image, args.value)
        else:
            parser.error(f"Unsupported command: {args.command}")
            return 2
        destination = save_image(args.output, result)
        print(f"Saved processed image: {destination}")
        return 0
    except (FileNotFoundError, ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
