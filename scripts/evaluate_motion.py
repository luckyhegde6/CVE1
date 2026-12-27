"""Reproducible Project 04 optical-flow evidence generator."""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cve1.motion import MotionConfig, analyze_frame_pair

SEED = 20261226
WIDTH = 320
HEIGHT = 240
ROI = (40, 0, 280, 240)
DISPLACEMENT_Y = 8.0
PAIRS = 5


def build_traffic_frames(*, seed: int = SEED) -> tuple[np.ndarray, np.ndarray]:
    """Return two deterministic traffic-style frames with known ROI motion."""
    rng = np.random.default_rng(seed)
    # Textured asphalt across the roadway; static shoulder outside the ROI.
    texture = rng.integers(40, 200, size=(HEIGHT + 40, WIDTH, 3), dtype=np.uint8)
    frame0 = np.full((HEIGHT, WIDTH, 3), 30, dtype=np.uint8)
    x0, y0, x1, y1 = ROI
    frame0[y0:y1, x0:x1] = texture[20 : 20 + (y1 - y0), x0:x1]
    # Lane markings and a high-contrast vehicle patch inside the roadway.
    for y in range(10, HEIGHT, 40):
        cv2.rectangle(frame0, (156, y), (164, y + 18), (235, 235, 235), -1)
    cv2.rectangle(frame0, (85, 90), (135, 150), (200, 80, 40), -1)
    cv2.rectangle(frame0, (85, 90), (135, 150), (255, 220, 90), 1)
    cv2.putText(
        frame0, "CAR", (90, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1
    )

    shift = int(DISPLACEMENT_Y)
    frame1 = np.full((HEIGHT, WIDTH, 3), 30, dtype=np.uint8)
    # Road content shifted downward by known displacement (camera motion).
    frame1[y0:y1, x0:x1] = texture[20 - shift : 20 - shift + (y1 - y0), x0:x1]
    for y in range(10 + shift, HEIGHT, 40):
        cv2.rectangle(frame1, (156, y), (164, y + 18), (235, 235, 235), -1)
    cv2.rectangle(frame1, (85, 90 + shift), (135, 150 + shift), (200, 80, 40), -1)
    cv2.rectangle(frame1, (85, 90 + shift), (135, 150 + shift), (255, 220, 90), 1)
    cv2.putText(
        frame1,
        "CAR",
        (90, 125 + shift),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (255, 255, 255),
        1,
    )
    return frame0, frame1


def run_evaluation(output_dir: str | Path, *, pairs: int = PAIRS) -> dict[str, Any]:
    """Generate frame-pair flow evidence with endpoint-error proxies."""
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    config = MotionConfig(roi=ROI, max_corners=120, fps=30.0)
    rows: list[dict[str, Any]] = []
    overlay = None
    first_frame = None
    for index in range(pairs):
        prev, next_frame = build_traffic_frames(seed=SEED + index)
        if index == 0:
            first_frame = prev
        result = analyze_frame_pair(prev, next_frame, config=config)
        if index == 0:
            overlay = result.vector_image
        errors = [
            abs(track.dy - DISPLACEMENT_Y)
            for track in result.sparse
            if ROI[0] <= track.start[0] < ROI[2]
            and ROI[1] <= track.start[1] < ROI[3]
        ]
        rows.append(
            {
                "pair": index,
                "active_corners": result.active_corners,
                "median_sparse_magnitude_px": result.median_magnitude,
                "median_endpoint_error_px": round(statistics.median(errors), 3)
                if errors
                else None,
                "dense_mean_dx_dy": list(result.dense_mean),
                "processing_ms": result.processing_ms,
                "estimated_fps": result.estimated_fps,
            }
        )
    assert first_frame is not None and overlay is not None
    for name, image in (
        ("motion-frame.png", first_frame),
        ("motion-vector-overlay.png", overlay),
    ):
        written = cv2.imwrite(str(folder / name), image)
        if not (written[0] if isinstance(written, tuple) else written):
            raise OSError(f"Could not write evidence image: {name}")
    errors = [
        row["median_endpoint_error_px"]
        for row in rows
        if row["median_endpoint_error_px"] is not None
    ]
    magnitudes = [row["median_sparse_magnitude_px"] for row in rows]
    report = {
        "seed": SEED,
        "config": {"roi": list(ROI), "fps": config.fps, "pairs": pairs},
        "known_displacement_px": [0.0, DISPLACEMENT_Y],
        "pairs": rows,
        "summary": {
            "median_endpoint_error_px": round(statistics.median(errors), 3)
            if errors
            else None,
            "magnitude_stability_std_px": round(statistics.pstdev(magnitudes), 3),
            "mean_processing_ms": round(
                statistics.mean(row["processing_ms"] for row in rows), 3
            ),
            "median_processing_ms": round(
                statistics.median(row["processing_ms"] for row in rows), 3
            ),
            "mean_estimated_fps": round(
                statistics.mean(row["estimated_fps"] for row in rows), 2
            ),
        },
        "note": (
            "Synthetic textured traffic-style frames with known camera-motion "
            "displacement; endpoint error is a pixel proxy, not physical speed."
        ),
    }
    (folder / "motion-evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    """Generate and print the Project 04 motion evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("docs/assets/samples"))
    args = parser.parse_args()
    report = run_evaluation(args.output_dir)
    summary = report["summary"]
    print(
        f"pairs={len(report['pairs'])} "
        f"median_error={summary['median_endpoint_error_px']}px "
        f"stability_std={summary['magnitude_stability_std_px']}px "
        f"mean_fps={summary['mean_estimated_fps']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
