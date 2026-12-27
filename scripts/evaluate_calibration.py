"""Reproducible Project 03 calibration and document rectification evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cve1.calibration import (
    CalibrationConfig,
    calibrate_camera,
    find_checkerboard_corners,
    measure_distance,
    rectify_document,
    undistort_image,
)

SEED = 20261226
VIEW_WIDTH = 480
VIEW_HEIGHT = 360
BOARD_COLS = 9
BOARD_ROWS = 6
SQUARE_PIXELS = 40
MARGIN = 40
KNOWN_K = np.array([[420.0, 0.0, 240.0], [0.0, 420.0, 180.0], [0.0, 0.0, 1.0]])
KNOWN_D = np.array([[-0.12, 0.03, 0.0, 0.0, 0.0]])
PAGE_WIDTH_PX = 320
PAGE_HEIGHT_PX = 220
PAGE_WIDTH_CM = 21.0
SEGMENT_LENGTH_CM = 10.0


def checkerboard_template() -> np.ndarray:
    """Return a clean (cols+1) x (rows+1) square checkerboard on BGR canvas."""
    cols = BOARD_COLS + 1
    rows = BOARD_ROWS + 1
    width = cols * SQUARE_PIXELS + 2 * MARGIN
    height = rows * SQUARE_PIXELS + 2 * MARGIN
    canvas = np.full((height, width, 3), 235, dtype=np.uint8)
    for row in range(rows):
        for col in range(cols):
            if (row + col) % 2 == 0:
                y0 = MARGIN + row * SQUARE_PIXELS
                x0 = MARGIN + col * SQUARE_PIXELS
                canvas[y0 : y0 + SQUARE_PIXELS, x0 : x0 + SQUARE_PIXELS] = 25
    return canvas


def _forward_distort(undistorted: np.ndarray) -> np.ndarray:
    """Apply the known radial/tangential model to an undistorted image."""
    yy, xx = np.mgrid[0:VIEW_HEIGHT, 0:VIEW_WIDTH].astype(np.float64)
    inv_k = np.linalg.inv(KNOWN_K)
    x = inv_k[0, 0] * xx + inv_k[0, 2]
    y = inv_k[1, 1] * yy + inv_k[1, 2]
    r2 = x * x + y * y
    k1, k2, p1, p2, _ = KNOWN_D.ravel()
    radial = 1.0 + k1 * r2 + k2 * r2 * r2
    x_distorted = x * radial + 2 * p1 * x * y + p2 * (r2 + 2 * x * x)
    y_distorted = y * radial + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
    map_x = (KNOWN_K[0, 0] * x_distorted + KNOWN_K[0, 2]).astype(np.float32)
    map_y = (KNOWN_K[1, 1] * y_distorted + KNOWN_K[1, 2]).astype(np.float32)
    return cv2.remap(undistorted, map_x, map_y, cv2.INTER_LINEAR)


def build_calibration_views(
    *, config: CalibrationConfig | None = None
) -> list[np.ndarray]:
    """Render six deterministic distorted checkerboard views from known poses."""
    settings = config or CalibrationConfig(board_size=(BOARD_COLS, BOARD_ROWS))
    board = checkerboard_template()
    cols, rows = settings.board_size
    object_points = np.zeros((rows * cols, 3), dtype=np.float32)
    object_points[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2)
    # Six varied poses (rotation vector, translation vector) in cm.
    poses = [
        ((0.05, -0.12, 0.03), (0.0, 0.0, 20.0)),
        ((0.32, -0.25, 0.10), (-0.4, 0.3, 19.0)),
        ((-0.28, 0.30, -0.08), (0.4, -0.3, 21.0)),
        ((0.18, 0.22, 0.24), (0.3, 0.4, 22.0)),
        ((-0.35, -0.18, -0.20), (-0.4, -0.3, 19.5)),
        ((0.10, -0.05, -0.12), (0.0, 0.2, 18.0)),
    ]
    # Board-pixel -> object-cm plane coordinates (Z=0, inner-corner origin).
    offset = (MARGIN + SQUARE_PIXELS) / SQUARE_PIXELS
    pixel_to_object = np.array(
        [
            [1.0 / SQUARE_PIXELS, 0.0, -offset],
            [0.0, 1.0 / SQUARE_PIXELS, -offset],
            [0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0],
        ]
    )
    views: list[np.ndarray] = []
    for rvec_tuple, tvec_tuple in poses:
        rvec = np.asarray(rvec_tuple, dtype=np.float64)
        tvec = np.asarray(tvec_tuple, dtype=np.float64)
        rotation, _ = cv2.Rodrigues(rvec)
        extrinsic = np.hstack([rotation, tvec.reshape(3, 1)])
        homography = (KNOWN_K @ extrinsic @ pixel_to_object).astype(np.float64)
        undistorted = cv2.warpPerspective(
            board, homography, (VIEW_WIDTH, VIEW_HEIGHT), flags=cv2.INTER_LINEAR
        )
        views.append(_forward_distort(undistorted))
    return views


def build_document_scene() -> dict[str, Any]:
    """Return a perspective document, its ordered quad, and metric ground truth."""
    page = np.full((PAGE_HEIGHT_PX, PAGE_WIDTH_PX, 3), 240, dtype=np.uint8)
    cv2.rectangle(
        page, (10, 10), (PAGE_WIDTH_PX - 11, PAGE_HEIGHT_PX - 11), (60, 60, 60), 2
    )
    for row in range(40, PAGE_HEIGHT_PX - 30, 24):
        cv2.line(page, (30, row), (PAGE_WIDTH_PX - 30, row), (150, 150, 150), 2)
    segment_px = round(SEGMENT_LENGTH_CM / PAGE_WIDTH_CM * PAGE_WIDTH_PX)
    start = (30.0, 45.0)
    end = (30.0 + segment_px, 45.0)
    cv2.line(
        page,
        (round(start[0]), round(start[1])),
        (round(end[0]), round(end[1])),
        (0, 0, 220),
        3,
    )

    src = np.float32(
        [
            [0, 0],
            [PAGE_WIDTH_PX - 1, 0],
            [PAGE_WIDTH_PX - 1, PAGE_HEIGHT_PX - 1],
            [0, PAGE_HEIGHT_PX - 1],
        ]
    )
    quad = np.float32([[62, 38], [402, 58], [378, 318], [48, 292]])
    matrix = cv2.getPerspectiveTransform(src, quad)
    scene = np.full((VIEW_HEIGHT, VIEW_WIDTH, 3), 35, dtype=np.uint8)
    warped_page = cv2.warpPerspective(
        page, matrix, (VIEW_WIDTH, VIEW_HEIGHT), flags=cv2.INTER_LINEAR
    )
    mask = cv2.warpPerspective(
        np.full((PAGE_HEIGHT_PX, PAGE_WIDTH_PX), 255, dtype=np.uint8),
        matrix,
        (VIEW_WIDTH, VIEW_HEIGHT),
    )
    scene[mask > 127] = warped_page[mask > 127]
    return {
        "scene": scene,
        "quad": [tuple(map(float, point)) for point in quad],
        "rectified_segment": [start, end],
        "expected_cm": SEGMENT_LENGTH_CM,
        "pixels_per_unit": PAGE_WIDTH_PX / PAGE_WIDTH_CM,
    }


def run_evaluation(output_dir: str | Path) -> dict[str, Any]:
    """Generate geometric evidence and measured calibration/measurement metrics."""
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    config = CalibrationConfig(
        board_size=(BOARD_COLS, BOARD_ROWS),
        square_size=1.0,
        square_unit="cm",
    )
    views = build_calibration_views(config=config)
    result = calibrate_camera(views, config=config)
    sample_corners = find_checkerboard_corners(views[0], config=config)
    undistorted = undistort_image(views[0], result)
    evidence_images = (
        ("checkerboard-view.png", views[0]),
        ("checkerboard-undistorted.png", undistorted),
    )
    for name, image in evidence_images:
        written = cv2.imwrite(str(folder / name), image)
        if not (written[0] if isinstance(written, tuple) else written):
            raise OSError(f"Could not write evidence image: {name}")

    document = build_document_scene()
    rectified = rectify_document(document["scene"], document["quad"])
    document_images = (
        ("document-perspective.png", document["scene"]),
        ("document-rectified.png", rectified),
    )
    for name, image in document_images:
        written = cv2.imwrite(str(folder / name), image)
        if not (written[0] if isinstance(written, tuple) else written):
            raise OSError(f"Could not write evidence image: {name}")
    first, second = document["rectified_segment"]
    measurement = measure_distance(
        first,
        second,
        pixels_per_unit=document["pixels_per_unit"],
        unit=config.square_unit,
    )
    error_pct = (
        abs(measurement["value"] - document["expected_cm"])
        / document["expected_cm"]
        * 100
    )
    report = {
        "seed": SEED,
        "config": {
            "board_size": list(config.board_size),
            "square_size": config.square_size,
            "square_unit": config.square_unit,
        },
        "calibration": {
            "views_used": result.views_used,
            "image_size": list(result.image_size),
            "reprojection_error_px": result.reprojection_error,
            "per_view_errors_px": list(result.per_view_errors),
            "camera_matrix": result.camera_matrix.tolist(),
            "dist_coeffs": result.dist_coeffs.tolist(),
            "detected_corners_view_0": int(sample_corners.shape[0]),
        },
        "document": {
            "rectified_size": [int(rectified.shape[1]), int(rectified.shape[0])],
            "pixels_per_unit": document["pixels_per_unit"],
            "expected_length": document["expected_cm"],
            "measured": measurement,
            "error_pct": round(error_pct, 3),
        },
        "note": (
            "Synthetic perspective views without physical lens distortion; "
            "calibration scale follows the caller's square_size and square_unit."
        ),
    }
    (folder / "calibration-evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    """Generate and print the Project 03 calibration evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("docs/assets/samples"))
    args = parser.parse_args()
    report = run_evaluation(args.output_dir)
    print(
        f"views={report['calibration']['views_used']} "
        f"reprojection_error={report['calibration']['reprojection_error_px']}px "
        f"measured_length={report['document']['measured']['value']}"
        f"{report['document']['measured']['unit']} "
        f"error={report['document']['error_pct']}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
