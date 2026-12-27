"""Reproducible Project 09 multi-object tracking evidence generator."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cve1.tracking import (
    Detection,
    TrackerConfig,
    evaluate_tracking,
    run_tracking_sequence,
    visualize_tracks,
)

SEED = 20261226
FRAMES = 60
WIDTH = 360
HEIGHT = 220
CONFIG = TrackerConfig(
    max_age=6,
    min_hits=2,
    iou_threshold=0.25,
    velocity_weight=0.5,
    duplicate_iou=0.9,
)


def build_sequence(
    *, seed: int = SEED
) -> tuple[list[Detection], dict[int, list[Detection]]]:
    """Return deterministic detector outputs and ground truth over 60 frames."""
    rng = np.random.default_rng(seed)
    detections: list[Detection] = []
    truth: dict[int, list[Detection]] = {}
    for frame in range(FRAMES):
        items = [
            Detection(
                frame, (10.0 + 3.0 * frame, 30.0, 44.0 + 3.0 * frame, 48.0),
                label="car-a",
            ),
            Detection(
                frame,
                (300.0 - 2.4 * frame, 32.0, 334.0 - 2.4 * frame, 50.0),
                label="car-b",
            ),
            Detection(
                frame,
                (150.0, 90.0 + 1.5 * frame, 166.0, 112.0 + 1.5 * frame),
                label="ped-p",
            ),
        ]
        truth[frame] = items
        for item in items:
            # Pedestrian occlusion from frames 22-25 (within max_age).
            if item.label == "ped-p" and 22 <= frame <= 25:
                continue
            x1, y1, x2, y2 = item.bbox
            jitter = rng.uniform(-0.5, 0.5, size=4)
            noisy = (x1 + jitter[0], y1 + jitter[1], x2 + jitter[2], y2 + jitter[3])
            detections.append(
                Detection(frame, noisy, confidence=0.95, label=item.label)
            )
            if frame % 15 == 0 and item.label == "car-a":
                detections.append(
                    Detection(frame, noisy, confidence=0.85, label=item.label)
                )
        if frame in {7, 41}:
            detections.append(
                Detection(
                    frame,
                    (250.0, 150.0, 258.0, 158.0),
                    confidence=0.7,
                    label="false-positive",
                )
            )
    return detections, truth


def run_evaluation(output_dir: str | Path) -> dict[str, Any]:
    """Generate trajectory overlay and measured MOT metrics."""
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    detections, truth = build_sequence()
    started = time.perf_counter()
    tracks_by_frame = run_tracking_sequence(detections, config=CONFIG)
    elapsed_ms = (time.perf_counter() - started) * 1000
    metrics = evaluate_tracking(tracks_by_frame, truth)

    last_frame = FRAMES - 1
    canvas = np.full((HEIGHT, WIDTH, 3), 28, dtype=np.uint8)
    for item in truth[last_frame]:
        x1, y1, x2, y2 = (int(round(v)) for v in item.bbox)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (90, 90, 90), 1)
    overlay = visualize_tracks(canvas, tracks_by_frame.get(last_frame, []))
    written = cv2.imwrite(str(folder / "tracking-overlay.png"), overlay)
    if not (written[0] if isinstance(written, tuple) else written):
        raise OSError("Could not write tracking overlay")

    report = {
        "seed": SEED,
        "frames": FRAMES,
        "config": {
            "max_age": CONFIG.max_age,
            "min_hits": CONFIG.min_hits,
            "iou_threshold": CONFIG.iou_threshold,
            "velocity_weight": CONFIG.velocity_weight,
            "duplicate_iou": CONFIG.duplicate_iou,
        },
        "metrics": metrics,
        "runtime_ms": round(elapsed_ms, 3),
        "processing_fps": (
            round(FRAMES * 1000 / elapsed_ms, 2) if elapsed_ms > 0 else 0.0
        ),
        "overlay": str(folder / "tracking-overlay.png"),
        "note": (
            "Deterministic synthetic detections with jitter, occlusion, "
            "duplicates, and two false positives; no detector model is evaluated."
        ),
    }
    (folder / "tracking-evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    """Generate and print Project 09 tracking evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("docs/assets/samples"))
    args = parser.parse_args()
    report = run_evaluation(args.output_dir)
    metrics = report["metrics"]
    print(
        f"MOTA={metrics['mota']} IDF1={metrics['idf1']} HOTA={metrics['hota']} "
        f"IDSW={metrics['idsw']} FP={metrics['fp']} FN={metrics['fn']} "
        f"FPS={report['processing_fps']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
