"""Reproducible Project 10 visual odometry and sparse map evidence generator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cve1.vo import (
    DEFAULT_K,
    VOConfig,
    evaluate_trajectory,
    run_visual_odometry,
    visualize_map,
)

SEED = 20261226
CONFIG = VOConfig(
    scale=0.072,
    min_inliers=8,
    max_features=1200,
    keyframe_stride=3,
    loop_closure_distance=1.5,
    loop_inlier_ratio=0.5,
)


def build_scene(*, seed: int = SEED) -> tuple[np.ndarray, list[tuple[int, int, int]]]:
    rng = np.random.default_rng(seed)
    points = np.column_stack(
        [
            rng.uniform(-1.8, 1.8, 600),
            rng.uniform(-1.0, 1.0, 600),
            rng.uniform(2.2, 6.5, 600),
        ]
    )
    colors = [
        (int(c), int(rng.integers(80, 255)), int(rng.integers(80, 255)))
        for c in rng.integers(80, 255, 600)
    ]
    return points, colors


def build_trajectory() -> list[tuple[np.ndarray, np.ndarray]]:
    """Forward arc then partial return, giving a near-loop path."""
    poses: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(9):
        rotation, _ = cv2.Rodrigues(np.array([0.0, 0.005 * i, 0.0]))
        poses.append(
            (rotation, np.array([0.04 * i, 0.0, 0.06 * i], dtype=np.float64))
        )
    for i in range(9):
        step = i + 1
        rotation, _ = cv2.Rodrigues(np.array([0.0, 0.005 * (8 - step), 0.0]))
        poses.append(
            (
                rotation,
                np.array([0.04 * (8 - step), 0.0, 0.06 * (8 - step)], dtype=np.float64),
            )
        )
    return poses


def render_frame(
    rotation: np.ndarray,
    translation: np.ndarray,
    points: np.ndarray,
    colors: list[tuple[int, int, int]],
) -> np.ndarray:
    canvas = np.full((360, 480, 3), 30, dtype=np.uint8)
    camera_points = (points - translation.reshape(1, 3)) @ rotation
    projected, _ = cv2.projectPoints(
        camera_points, np.zeros(3), np.zeros(3), DEFAULT_K, None
    )
    for point, (x, y), color in zip(
        points, projected.reshape(-1, 2), colors, strict=True
    ):
        if point[2] <= 0:
            continue
        px, py = int(round(x)), int(round(y))
        if not (6 <= px < 474 and 6 <= py < 354):
            continue
        cv2.rectangle(canvas, (px - 3, py - 3), (px + 3, py + 3), color, -1)
        cv2.rectangle(canvas, (px - 3, py - 3), (px + 3, py + 3), (255, 255, 255), 1)
    return canvas


def run_evaluation(output_dir: str | Path) -> dict[str, Any]:
    """Generate the trajectory/map visual and measured VO metrics."""
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    points, colors = build_scene()
    poses = build_trajectory()
    frames = [render_frame(R, t, points, colors) for R, t in poses]
    result = run_visual_odometry(frames, config=CONFIG)
    metrics = evaluate_trajectory(result, [t for _, t in poses])
    overlay = visualize_map(result)
    written = cv2.imwrite(str(folder / "vo-map.png"), overlay)
    if not (written[0] if isinstance(written, tuple) else written):
        raise OSError("Could not write VO map visualization")

    report = {
        "seed": SEED,
        "frames": len(frames),
        "config": {
            "scale": CONFIG.scale,
            "min_inliers": CONFIG.min_inliers,
            "keyframe_stride": CONFIG.keyframe_stride,
            "loop_closure_distance": CONFIG.loop_closure_distance,
        },
        "metrics": metrics,
        "trajectory_length": result.trajectory_length,
        "loop_closure_pairs": [list(pair) for pair in result.loop_closures],
        "map": str(folder / "vo-map.png"),
        "note": (
            "Synthetic 3D point scene and calibrated pinhole camera; trajectory "
            "RMSE is measured after similarity alignment to expose monocular "
            "scale ambiguity. No real dataset or bundle adjustment is used."
        ),
    }
    (folder / "vo-evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    """Generate and print Project 10 visual-odometry evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("docs/assets/samples"))
    args = parser.parse_args()
    report = run_evaluation(args.output_dir)
    metrics = report["metrics"]
    print(
        f"frames={metrics['frames']} aligned_rmse={metrics['aligned_rmse']} "
        f"scale_factor={metrics['scale_factor']} "
        f"reproj={metrics['mean_reprojection_error_px']}px "
        f"map_points={metrics['map_points']} loops={metrics['loop_closures']} "
        f"failed={metrics['failed_frames']} runtime={metrics['processing_ms']}ms"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
