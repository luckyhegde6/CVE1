"""Command-line interface for the CVE1 starter playground."""

import argparse
from collections.abc import Sequence

from cve1.image_io import image_metadata, load_image, save_image
from cve1.local_api import LocalToolServer
from cve1.opencode import OpenCodeClient, OpenCodeError
from cve1.orchestration import OrchestrationHarness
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

    models = subparsers.add_parser("models", help="list available OpenCode models")
    models.add_argument(
        "--free", action="store_true", help="show explicitly free models"
    )
    models.add_argument(
        "--images", action="store_true", help="require image input support"
    )

    ask = subparsers.add_parser("ask", help="send a prompt to an OpenCode model")
    _add_model_prompt_args(ask)
    image = subparsers.add_parser("analyze-image", help="analyze a local image")
    image.add_argument("model", help="model ID or provider/model")
    image.add_argument("image")
    image.add_argument("prompt", nargs="+", help="prompt text")
    video = subparsers.add_parser("analyze-video", help="analyze sampled video frames")
    video.add_argument("model", help="model ID or provider/model")
    video.add_argument("video")
    video.add_argument("prompt", nargs="+", help="prompt text")
    video.add_argument("--max-frames", type=int, default=8)

    image_generation = subparsers.add_parser(
        "generate-image", help="generate an image through OpenCode"
    )
    image_generation.add_argument("model", help="model ID or provider/model")
    image_generation.add_argument("output")
    image_generation.add_argument("prompt", nargs="+", help="prompt text")
    image_generation.add_argument(
        "--provider",
        choices=("openai", "google", "xai", "minimax", "openrouter"),
        default="openai",
    )
    video_generation = subparsers.add_parser(
        "generate-video", help="generate a video through OpenCode"
    )
    video_generation.add_argument("model", help="model ID or provider/model")
    video_generation.add_argument("output")
    video_generation.add_argument("prompt", nargs="+", help="prompt text")
    video_generation.add_argument("--duration", type=int, default=6)
    video_generation.add_argument("--resolution", default="720p")
    video_generation.add_argument("--aspect-ratio", default="16:9")
    for action in (ask, image, video, image_generation, video_generation):
        action.add_argument(
            "--allow-paid",
            action="store_true",
            help="allow models not explicitly marked free by live catalog metadata",
        )
        action.add_argument("--workers", type=int, default=4)
        action.add_argument("--queue-capacity", type=int, default=16)
    models.add_argument("--workers", type=int, default=4)
    models.add_argument("--queue-capacity", type=int, default=16)
    local_tools = subparsers.add_parser(
        "local-tools", help="start the authenticated localhost image/video UI"
    )
    local_tools.add_argument("--host", default="127.0.0.1")
    local_tools.add_argument("--port", type=int, default=8765)
    local_tools.add_argument("--workers", type=int, default=4)
    local_tools.add_argument("--queue-capacity", type=int, default=16)
    return parser


def _add_model_prompt_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("model", help="model ID or provider/model")
    parser.add_argument("prompt", nargs="+", help="prompt text")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "local-tools":
        try:
            with OrchestrationHarness(
                max_workers=args.workers, queue_capacity=args.queue_capacity
            ) as harness:
                with LocalToolServer(
                    host=args.host, port=args.port, harness=harness
                ) as server:
                    print(f"Open CVE1 Local Media Tools: {server.origin}")
                    server.serve_forever()
        except KeyboardInterrupt:
            print("CVE1 Local Media Tools stopped.")
        except (ValueError, OSError) as error:
            parser.exit(2, f"error: {error}\n")
        return 0
    if args.command in {
        "models",
        "ask",
        "analyze-image",
        "analyze-video",
        "generate-image",
        "generate-video",
    }:
        return _run_remote_command(args, parser)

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


def _run_remote_command(
    args: argparse.Namespace, parser: argparse.ArgumentParser
) -> int:
    try:
        with OrchestrationHarness(
            max_workers=args.workers, queue_capacity=args.queue_capacity
        ) as harness:
            client = OpenCodeClient(harness=harness)
            if args.command == "models":
                for model in client.list_models(
                    free_only=args.free, accepts_images=args.images
                ):
                    cost = "free" if model.is_free else "paid/unknown"
                    print(
                        f"{model.qualified_id}\t{cost}\t"
                        f"input={','.join(model.input_modalities)}\t"
                        f"output={','.join(model.output_modalities)}"
                    )
                return 0
            prompt = " ".join(args.prompt)
            if args.command == "ask":
                print(
                    client.generate_text(
                        args.model, prompt, allow_paid=args.allow_paid
                    )
                )
            elif args.command == "analyze-image":
                print(
                    client.analyze_image(
                        args.model, prompt, args.image, allow_paid=args.allow_paid
                    )
                )
            elif args.command == "analyze-video":
                print(
                    client.analyze_video(
                        args.model,
                        prompt,
                        args.video,
                        max_frames=args.max_frames,
                        allow_paid=args.allow_paid,
                    )
                )
            elif args.command == "generate-image":
                destination = client.generate_image(
                    args.model,
                    prompt,
                    args.output,
                    provider=args.provider,
                    allow_paid=args.allow_paid,
                )
                print(f"Saved generated image: {destination}")
            else:
                destination = client.generate_video(
                    args.model,
                    prompt,
                    args.output,
                    duration=args.duration,
                    resolution=args.resolution,
                    aspect_ratio=args.aspect_ratio,
                    allow_paid=args.allow_paid,
                )
                print(f"Saved generated video: {destination}")
            return 0
    except (OpenCodeError, FileNotFoundError, ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
