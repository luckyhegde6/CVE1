"""Checkerboard camera calibration, undistortion, and document rectification."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import cv2
import numpy as np

from cve1.image_io import ImageArray

MAX_OUTPUT_DIMENSION = 4096


@dataclass(frozen=True)
class CalibrationConfig:
    """Checkerboard geometry, view bounds, and sub-pixel refinement settings."""

    board_size: tuple[int, int] = (9, 6)  # inner corners (columns, rows)
    square_size: float = 1.0
    square_unit: str = "cm"
    min_views: int = 3
    max_views: int = 20
    subpix_window: int = 11
    subpix_iterations: int = 30
    subpix_epsilon: float = 0.001

    def __post_init__(self) -> None:
        cols, rows = self.board_size
        if (
            isinstance(cols, bool)
            or isinstance(rows, bool)
            or not isinstance(cols, int)
            or not isinstance(rows, int)
            or cols < 3
            or rows < 3
        ):
            raise ValueError("board_size must contain two integers of at least 3.")
        if (
            isinstance(self.square_size, bool)
            or not isinstance(self.square_size, (int, float))
            or not math.isfinite(self.square_size)
            or self.square_size <= 0
        ):
            raise ValueError("square_size must be a positive finite number.")
        if not isinstance(self.square_unit, str) or not self.square_unit.strip():
            raise ValueError("square_unit must be a non-empty string.")
        if not 2 <= self.min_views <= self.max_views:
            raise ValueError("min_views and max_views must satisfy 2 <= min <= max.")
        if (
            isinstance(self.subpix_window, bool)
            or not isinstance(self.subpix_window, int)
            or self.subpix_window < 3
            or self.subpix_window > 41
            or self.subpix_window % 2 == 0
        ):
            raise ValueError("subpix_window must be an odd integer from 3 to 41.")
        if (
            isinstance(self.subpix_iterations, bool)
            or not isinstance(self.subpix_iterations, int)
            or not 1 <= self.subpix_iterations <= 100
        ):
            raise ValueError("subpix_iterations must be between 1 and 100.")
        if (
            isinstance(self.subpix_epsilon, bool)
            or not isinstance(self.subpix_epsilon, (int, float))
            or not math.isfinite(self.subpix_epsilon)
            or self.subpix_epsilon <= 0
        ):
            raise ValueError("subpix_epsilon must be positive and finite.")


@dataclass(frozen=True)
class CalibrationResult:
    """Calibrated intrinsics, distortion, and measured reprojection error."""

    camera_matrix: np.ndarray
    dist_coeffs: np.ndarray
    reprojection_error: float
    per_view_errors: tuple[float, ...]
    views_used: int
    image_size: tuple[int, int]  # width, height
    square_size: float
    square_unit: str
    rvecs: tuple[np.ndarray, ...]
    tvecs: tuple[np.ndarray, ...]


def _to_gray(image: ImageArray) -> np.ndarray:
    if image.dtype != np.uint8 or image.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    if image.ndim == 2:
        return image
    if image.shape[2] != 3:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def find_checkerboard_corners(
    image: ImageArray, *, config: CalibrationConfig | None = None
) -> np.ndarray:
    """Detect and sub-pixel refine inner checkerboard corners (N, 1, 2)."""
    settings = config or CalibrationConfig()
    gray = _to_gray(image)
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
    found, corners = cv2.findChessboardCorners(gray, settings.board_size, flags)
    if not found or corners is None:
        raise ValueError(
            f"Checkerboard {settings.board_size} not detected; check blur, "
            "occlusion, and framing."
        )
    criteria = (
        cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
        settings.subpix_iterations,
        settings.subpix_epsilon,
    )
    refined = cv2.cornerSubPix(
        gray,
        corners,
        (settings.subpix_window, settings.subpix_window),
        (-1, -1),
        criteria,
    )
    return refined


def calibrate_camera(
    images: Sequence[ImageArray], *, config: CalibrationConfig | None = None
) -> CalibrationResult:
    """Calibrate from multiple checkerboard views and report reprojection error."""
    settings = config or CalibrationConfig()
    if not isinstance(images, Sequence) or not (
        settings.min_views <= len(images) <= settings.max_views
    ):
        raise ValueError(
            f"Provide between {settings.min_views} and {settings.max_views} "
            "checkerboard views."
        )
    gray_views = [_to_gray(image) for image in images]
    image_size = (gray_views[0].shape[1], gray_views[0].shape[0])
    if any((gray.shape[1], gray.shape[0]) != image_size for gray in gray_views):
        raise ValueError("All calibration views must share the same dimensions.")

    cols, rows = settings.board_size
    grid = np.zeros((rows * cols, 3), dtype=np.float32)
    grid[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * settings.square_size
    object_points: list[np.ndarray] = []
    image_points: list[np.ndarray] = []
    for index, gray in enumerate(gray_views):
        flags = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
        found, corners = cv2.findChessboardCorners(gray, settings.board_size, flags)
        if not found or corners is None:
            raise ValueError(
                f"Checkerboard not detected in view {index}; check blur, "
                "occlusion, or insufficient coverage."
            )
        criteria = (
            cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
            settings.subpix_iterations,
            settings.subpix_epsilon,
        )
        refined = cv2.cornerSubPix(
            gray,
            corners,
            (settings.subpix_window, settings.subpix_window),
            (-1, -1),
            criteria,
        )
        object_points.append(grid)
        image_points.append(refined)

    error, camera_matrix, dist_coeffs, rvecs, tvecs = cv2.calibrateCamera(
        object_points, image_points, image_size, None, None
    )
    per_view_errors: list[float] = []
    for obj, img, rvec, tvec in zip(
        object_points, image_points, rvecs, tvecs, strict=True
    ):
        projected, _ = cv2.projectPoints(obj, rvec, tvec, camera_matrix, dist_coeffs)
        detected = np.asarray(img, dtype=np.float64).reshape(-1, 1, 2)
        reprojected = np.asarray(projected, dtype=np.float64).reshape(-1, 1, 2)
        per_view_errors.append(
            round(
                float(np.sqrt(np.mean(np.sum((detected - reprojected) ** 2, axis=2)))),
                4,
            )
        )
    return CalibrationResult(
        camera_matrix=np.asarray(camera_matrix, dtype=np.float64),
        dist_coeffs=np.asarray(dist_coeffs, dtype=np.float64),
        reprojection_error=round(float(error), 4),
        per_view_errors=tuple(per_view_errors),
        views_used=len(images),
        image_size=image_size,
        square_size=settings.square_size,
        square_unit=settings.square_unit,
        rvecs=tuple(np.asarray(item, dtype=np.float64) for item in rvecs),
        tvecs=tuple(np.asarray(item, dtype=np.float64) for item in tvecs),
    )


def undistort_image(image: ImageArray, result: CalibrationResult) -> np.ndarray:
    """Remove radial and tangential distortion using calibrated parameters."""
    if image.dtype != np.uint8 or image.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    return cv2.undistort(image, result.camera_matrix, result.dist_coeffs)


def order_document_corners(
    corners: Sequence[tuple[float, float]],
) -> np.ndarray:
    """Order four points as top-left, top-right, bottom-right, bottom-left."""
    if len(corners) != 4:
        raise ValueError("A document quad requires exactly four corners.")
    points = np.asarray(corners, dtype=np.float64)
    if not np.all(np.isfinite(points)):
        raise ValueError("Document corners must be finite.")
    ordered = np.zeros((4, 2), dtype=np.float32)
    sums = points.sum(axis=1)
    ordered[0] = points[int(np.argmin(sums))]
    ordered[2] = points[int(np.argmax(sums))]
    extremes = {int(np.argmin(sums)), int(np.argmax(sums))}
    remaining = [index for index in range(4) if index not in extremes]
    diffs = points[remaining, 0] - points[remaining, 1]
    ordered[1] = points[remaining[int(np.argmax(diffs))]]
    ordered[3] = points[remaining[int(np.argmin(diffs))]]
    if not cv2.isContourConvex(np.asarray([ordered], dtype=np.float32)):
        raise ValueError("Document corners must form a convex quadrilateral.")
    area = abs(cv2.contourArea(np.asarray([ordered], dtype=np.float32)))
    if area < 1.0:
        raise ValueError("Document quadrilateral area is degenerate.")
    return ordered


def rectify_document(
    image: ImageArray,
    corners: Sequence[tuple[float, float]],
    *,
    output_size: tuple[int, int] | None = None,
) -> np.ndarray:
    """Warp an ordered (or unordered) document quadrilateral to front-parallel."""
    if image.dtype != np.uint8 or image.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    quad = order_document_corners(corners)
    top_left, top_right, bottom_right, bottom_left = quad
    if output_size is None:
        top_width = float(np.linalg.norm(top_right - top_left))
        bottom_width = float(np.linalg.norm(bottom_right - bottom_left))
        left_height = float(np.linalg.norm(bottom_left - top_left))
        right_height = float(np.linalg.norm(bottom_right - top_right))
        width = int(round((top_width + bottom_width) / 2))
        height = int(round((left_height + right_height) / 2))
    else:
        width, height = output_size
    if not (1 <= width <= MAX_OUTPUT_DIMENSION and 1 <= height <= MAX_OUTPUT_DIMENSION):
        raise ValueError(
            f"Rectified dimensions must be between 1 and {MAX_OUTPUT_DIMENSION}."
        )
    source = np.float32([top_left, top_right, bottom_right, bottom_left])
    destination = np.float32(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]]
    )
    transform = cv2.getPerspectiveTransform(source, destination)
    return cv2.warpPerspective(image, transform, (width, height))


def measure_distance(
    first: tuple[float, float],
    second: tuple[float, float],
    *,
    pixels_per_unit: float,
    unit: str,
) -> dict[str, float | str]:
    """Convert a pixel distance in a rectified image into declared units."""
    if (
        isinstance(pixels_per_unit, bool)
        or not isinstance(pixels_per_unit, (int, float))
        or not math.isfinite(pixels_per_unit)
        or pixels_per_unit <= 0
    ):
        raise ValueError("pixels_per_unit must be a positive finite number.")
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("unit must be a non-empty string.")
    pixels = math.hypot(second[0] - first[0], second[1] - first[1])
    return {
        "pixels": round(pixels, 3),
        "value": round(pixels / pixels_per_unit, 4),
        "unit": unit,
    }
