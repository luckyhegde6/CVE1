"""Reproducible Project 05 stereo disparity and depth evidence generator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cve1.stereo import StereoConfig, analyze_stereo_pair, evaluate_depth

SEED = 20261226
WIDTH = 320
HEIGHT = 240
BASELINE_M = 0.12
FOCAL_PX = 420.0
KNOWN_DEPTH_M = 1.26
OBSTACLE_DISPARITY = int(round(BASELINE_M * FOCAL_PX / KNOWN_DEPTH_M))  # 40 px
BACKGROUND_DISPARITY = 12
OBSTACLE_ROI = (100, 70, 220, 170)
# Excludes the disparity-jump transition band where SGBM has genuine ambiguity.
OBSTACLE_INTERIOR_ROI = (124, 82, 208, 158)


def build_stereo_scene(*, seed: int = SEED) -> dict[str, Any]:
    """Return a deterministic rectified pair and known obstacle disparity."""
    rng = np.random.default_rng(seed)
    world = rng.integers(40, 210, size=(HEIGHT, WIDTH + 100), dtype=np.uint8)
    world = cv2.GaussianBlur(world, (0, 0), 1.5)
    x0, y0, x1, y1 = OBSTACLE_ROI
    # Distinct obstacle texture breaks periodic ambiguity at the disparity jump.
    obstacle = rng.integers(20, 240, size=(y1 - y0, x1 - x0), dtype=np.uint8)
    obstacle = cv2.GaussianBlur(obstacle, (0, 0), 1.0)
    obstacle_start = int(round(50 + x0 - OBSTACLE_DISPARITY / 2))
    world[y0:y1, obstacle_start : obstacle_start + (x1 - x0)] = obstacle

    ground_truth = np.full((HEIGHT, WIDTH), BACKGROUND_DISPARITY, dtype=np.float32)
    ground_truth[y0:y1, x0:x1] = OBSTACLE_DISPARITY
    grid_x = np.arange(WIDTH, dtype=np.float32)[None, :]
    grid_y = np.repeat(np.arange(HEIGHT, dtype=np.float32)[:, None], WIDTH, axis=1)
    offset = 50.0  # padding in the shared world texture
    # Symmetric projection: left[x] = world[x - d/2], right[x] = world[x + d/2].
    left = cv2.remap(
        world, grid_x + offset - ground_truth / 2, grid_y, cv2.INTER_LINEAR
    )
    right = cv2.remap(
        world, grid_x + offset + ground_truth / 2, grid_y, cv2.INTER_LINEAR
    )
    # Textureless band and saturated reflective patch should reduce valid matches.
    left[20:50, 20:130] = right[20:50, 20:130] = 128
    left[180:215, 40:120] = right[180:215, 40:120] = 255
    return {
        "left": cv2.cvtColor(left, cv2.COLOR_GRAY2BGR),
        "right": cv2.cvtColor(right, cv2.COLOR_GRAY2BGR),
        "ground_truth_disparity": ground_truth,
    }


def run_evaluation(output_dir: str | Path) -> dict[str, Any]:
    """Generate stereo evidence and measured depth error."""
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    scene = build_stereo_scene()
    config = StereoConfig(
        baseline=BASELINE_M,
        focal_px=FOCAL_PX,
        min_depth=0.5,
        max_depth=5.0,
        num_disparities=64,
        block_size=7,
        uniqueness_ratio=15,
        invalid_disparity_threshold=5.0,
    )
    result = analyze_stereo_pair(scene["left"], scene["right"], config=config)
    metrics = evaluate_depth(result, KNOWN_DEPTH_M, roi=OBSTACLE_ROI)
    interior_metrics = evaluate_depth(
        result, KNOWN_DEPTH_M, roi=OBSTACLE_INTERIOR_ROI
    )

    disparity_display = np.zeros(result.disparity.shape, dtype=np.uint8)
    valid_disp = result.disparity > 0
    if np.any(valid_disp):
        d = result.disparity[valid_disp]
        disparity_display[valid_disp] = np.clip(d / 64.0 * 255, 0, 255).astype(np.uint8)
    depth_display = np.zeros(result.depth_m.shape, dtype=np.uint8)
    if result.mean_valid_depth_m is not None and np.any(result.valid_mask):
        valid_depth = result.depth_m[result.valid_mask]
        depth_display[result.valid_mask] = np.clip(
            (valid_depth - config.min_depth)
            / (config.max_depth - config.min_depth)
            * 255,
            0,
            255,
        ).astype(np.uint8)
    depth_color = cv2.applyColorMap(depth_display, cv2.COLORMAP_VIRIDIS)
    for name, image in (
        ("stereo-left.png", result.rectified_left),
        ("stereo-right.png", result.rectified_right),
        ("stereo-disparity.png", cv2.cvtColor(disparity_display, cv2.COLOR_GRAY2BGR)),
        ("stereo-depth.png", depth_color),
    ):
        written = cv2.imwrite(str(folder / name), image)
        if not (written[0] if isinstance(written, tuple) else written):
            raise OSError(f"Could not write evidence image: {name}")

    report = {
        "seed": SEED,
        "config": {
            "baseline_m": BASELINE_M,
            "focal_px": FOCAL_PX,
            "num_disparities": config.num_disparities,
            "block_size": config.block_size,
            "obstacle_roi": list(OBSTACLE_ROI),
            "obstacle_interior_roi": list(OBSTACLE_INTERIOR_ROI),
        },
        "ground_truth": {
            "obstacle_disparity_px": OBSTACLE_DISPARITY,
            "obstacle_depth_m": KNOWN_DEPTH_M,
            "background_disparity_px": BACKGROUND_DISPARITY,
        },
        "stereo": {
            "invalid_pct": result.invalid_pct,
            "mean_valid_depth_m": result.mean_valid_depth_m,
            "drift_px": result.drift_px,
            "drift_within_tolerance": result.drift_within_tolerance,
            "processing_ms": result.processing_ms,
        },
        "obstacle_evaluation": metrics,
        "obstacle_interior_evaluation": interior_metrics,
        "note": (
            "Synthetic rectified pair; invalid disparity is left as NaN depth "
            "rather than filled. At the disparity discontinuity, background and "
            "obstacle texture can match equally well, so full-ROI error is "
            "higher than interior error. Not a claim about real stereo hardware."
        ),
    }
    (folder / "stereo-evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    """Generate and print Project 05 stereo evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("docs/assets/samples"))
    args = parser.parse_args()
    report = run_evaluation(args.output_dir)
    metrics = report["obstacle_evaluation"]
    interior = report["obstacle_interior_evaluation"]
    print(
        f"invalid={report['stereo']['invalid_pct']}% "
        f"full_rel_error={metrics['relative_error_pct']}% "
        f"interior_rel_error={interior['relative_error_pct']}% "
        f"runtime={report['stereo']['processing_ms']}ms"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
