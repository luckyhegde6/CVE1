"""Reproducible Project 02 part-inspection evidence generator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cve1.inspection import InspectionConfig, evaluate_inspection, inspect_parts

SEED = 20261226


def build_inspection_scene(
    *, seed: int = SEED
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Return a deterministic synthetic part scene with ground-truth boxes."""
    canvas = np.zeros((240, 360, 3), dtype=np.uint8)
    parts: list[dict[str, Any]] = []

    def record(label: str, box: tuple[int, int, int, int]) -> None:
        parts.append({"label": label, "bbox": list(box)})

    cv2.circle(canvas, (60, 65), 24, (235, 235, 235), -1)
    record("circle", (36, 41, 48, 48))
    cv2.rectangle(canvas, (130, 42), (174, 86), (235, 235, 235), -1)
    record("square", (130, 42, 44, 44))
    cv2.rectangle(canvas, (210, 44), (285, 82), (235, 235, 235), -1)
    record("rectangle", (210, 44, 75, 38))
    # Washer with a centered hole; must be counted once.
    cv2.circle(canvas, (70, 165), 26, (235, 235, 235), -1)
    cv2.circle(canvas, (70, 165), 10, (0, 0, 0), -1)
    record("washer", (44, 139, 52, 52))
    # Border-touching part; excluded when exclude_border is enabled.
    cv2.rectangle(canvas, (0, 145), (32, 200), (235, 235, 235), -1)
    record("border_plate", (0, 145, 32, 55))

    rng = np.random.default_rng(seed)
    for _ in range(30):
        x, y = int(rng.integers(10, 350)), int(rng.integers(10, 230))
        canvas[y : y + 2, x : x + 2] = (245, 245, 245)
    return canvas, parts


def run_evaluation(
    output_dir: str | Path, *, exclude_border: bool = True
) -> dict[str, Any]:
    """Generate the fixture, inspect it, and write annotated + JSON evidence."""
    scene, parts = build_inspection_scene()
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    input_path = folder / "part-inspection-input.png"
    annotated_path = folder / "part-inspection-annotated.png"
    written = cv2.imwrite(str(input_path), scene)
    if not (written[0] if isinstance(written, tuple) else written):
        raise OSError(f"Could not write inspection fixture: {input_path}")
    config = InspectionConfig(
        threshold=127, min_area=100, exclude_border=exclude_border
    )
    result = inspect_parts(scene, config=config)
    written = cv2.imwrite(str(annotated_path), result.annotated)
    if not (written[0] if isinstance(written, tuple) else written):
        raise OSError(f"Could not write annotated image: {annotated_path}")
    expected = [
        part
        for part in parts
        if not (exclude_border and part["label"] == "border_plate")
    ]
    metrics = evaluate_inspection(
        result,
        expected_count=len(expected),
        expected_boxes=[tuple(part["bbox"]) for part in expected],
    )
    report = {
        "seed": SEED,
        "input": str(input_path),
        "annotated": str(annotated_path),
        "config": {
            "threshold": config.threshold,
            "min_area": config.min_area,
            "exclude_border": config.exclude_border,
            "morph_kernel": config.morph_kernel,
        },
        "expected_parts": expected,
        "metrics": metrics,
        "detected_parts": [
            {
                "label": part.label,
                "shape": part.shape,
                "bbox": list(part.bbox),
                "area": part.area,
                "circularity": part.circularity,
                "solidity": part.solidity,
                "extent": part.extent,
                "touches_border": part.touches_border,
            }
            for part in result.components
        ],
        "note": (
            "Measured on a self-authored synthetic scene; not a claim about "
            "real industrial camera performance."
        ),
    }
    (folder / "part-inspection-evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    """Generate and print the Project 02 inspection evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("docs/assets/samples"))
    parser.add_argument("--include-border", action="store_true")
    args = parser.parse_args()
    report = run_evaluation(args.output_dir, exclude_border=not args.include_border)
    metrics = report["metrics"]
    print(
        f"count={metrics['count']} expected={metrics['expected_count']} "
        f"accuracy={metrics['count_accuracy']} precision={metrics['precision']} "
        f"recall={metrics['recall']} runtime={metrics['runtime_ms']}ms"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
