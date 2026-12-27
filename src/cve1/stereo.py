"""Calibrated stereo disparity, invalid-aware depth, and error evaluation."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import cv2
import numpy as np

from cve1.image_io import ImageArray


@dataclass(frozen=True)
class StereoCalibration:
    """Symmetric calibrated stereo rig with translation in metres."""

    camera_matrix: np.ndarray
    dist_coeffs: np.ndarray
    rotation: np.ndarray
    translation: np.ndarray
    image_size: tuple[int, int]  # width, height

    def __post_init__(self) -> None:
        if self.camera_matrix.shape != (3, 3):
            raise ValueError("camera_matrix must be 3x3.")
        if self.rotation.shape != (3, 3):
            raise ValueError("rotation must be 3x3.")
        if self.translation.shape not in ((3,), (3, 1)):
            raise ValueError("translation must be a 3-vector in metres.")
        width, height = self.image_size
        if width < 2 or height < 2:
            raise ValueError("image_size must be positive.")


@dataclass(frozen=True)
class StereoConfig:
    """Disparity matching, metric depth range, and drift tolerance settings."""

    baseline: float = 0.12  # metres
    focal_px: float = 420.0
    min_disparity: int = 0
    num_disparities: int = 64
    block_size: int = 5
    uniqueness_ratio: int = 10
    speckle_window_size: int = 100
    speckle_range: int = 2
    disp12_max_diff: int = 1
    min_depth: float = 0.2
    max_depth: float = 20.0
    invalid_disparity_threshold: float = 1.0
    calibration_tolerance_px: float = 2.0

    def __post_init__(self) -> None:
        if (
            isinstance(self.baseline, bool)
            or not isinstance(self.baseline, (int, float))
            or not math.isfinite(self.baseline)
            or self.baseline <= 0
        ):
            raise ValueError("baseline must be positive and finite (metres).")
        if (
            isinstance(self.focal_px, bool)
            or not isinstance(self.focal_px, (int, float))
            or not math.isfinite(self.focal_px)
            or self.focal_px <= 0
        ):
            raise ValueError("focal_px must be positive and finite.")
        if self.num_disparities < 16 or self.num_disparities % 16 != 0:
            raise ValueError("num_disparities must be a multiple of 16 (≥ 16).")
        if (
            isinstance(self.block_size, bool)
            or not isinstance(self.block_size, int)
            or not 3 <= self.block_size <= 31
            or self.block_size % 2 == 0
        ):
            raise ValueError("block_size must be an odd integer from 3 to 31.")
        if not 0 <= self.uniqueness_ratio <= 100:
            raise ValueError("uniqueness_ratio must be between 0 and 100.")
        if not 0.0 <= self.min_depth < self.max_depth:
            raise ValueError("min_depth and max_depth must satisfy 0 <= min < max.")
        if self.invalid_disparity_threshold < 0:
            raise ValueError("invalid_disparity_threshold must be non-negative.")
        if self.calibration_tolerance_px < 0:
            raise ValueError("calibration_tolerance_px must be non-negative.")


@dataclass(frozen=True)
class StereoResult:
    """Disparity, metric depth (NaN where invalid), and calibration checks."""

    disparity: np.ndarray
    depth_m: np.ndarray
    valid_mask: np.ndarray
    invalid_pct: float
    mean_valid_depth_m: float | None
    drift_px: float | None
    drift_within_tolerance: bool
    rectified_left: np.ndarray
    rectified_right: np.ndarray
    processing_ms: float


def _to_gray(image: ImageArray) -> np.ndarray:
    if image.dtype != np.uint8 or image.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    if image.ndim == 2:
        return image
    if image.shape[2] != 3:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def rectify_stereo_pair(
    left: ImageArray, right: ImageArray, calibration: StereoCalibration
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rectify a stereo pair; return left, right, and reprojection matrix Q."""
    if left.shape[:2] != right.shape[:2]:
        raise ValueError("Stereo pair dimensions must match.")
    height, width = left.shape[:2]
    size = (width, height)
    rectified = cv2.stereoRectify(
        calibration.camera_matrix,
        calibration.dist_coeffs,
        calibration.camera_matrix,
        calibration.dist_coeffs,
        size,
        calibration.rotation,
        calibration.translation.reshape(3, 1),
        flags=cv2.CALIB_ZERO_DISPARITY,
        alpha=0,
    )
    # OpenCV 4 returns 9 values; OpenCV 5 returns (R1, R2, P1, P2, Q, roi1, roi2).
    if len(rectified) == 9:
        R1, R2, P1, P2, Q = rectified[4:9]
    else:
        R1, R2, P1, P2, Q = rectified[:5]
    left_maps = cv2.initUndistortRectifyMap(
        calibration.camera_matrix,
        calibration.dist_coeffs,
        R1,
        P1[:, :3],
        size,
        cv2.CV_32FC1,
    )
    right_maps = cv2.initUndistortRectifyMap(
        calibration.camera_matrix,
        calibration.dist_coeffs,
        R2,
        P2[:, :3],
        size,
        cv2.CV_32FC1,
    )
    return (
        cv2.remap(left, *left_maps, cv2.INTER_LINEAR),
        cv2.remap(right, *right_maps, cv2.INTER_LINEAR),
        Q,
    )


def disparity_to_depth(disparity: np.ndarray, config: StereoConfig) -> np.ndarray:
    """Convert pixels of disparity into metres with NaN for invalid estimates."""
    depth = np.full(disparity.shape, np.nan, dtype=np.float32)
    valid = np.isfinite(disparity) & (disparity > config.invalid_disparity_threshold)
    values = config.baseline * config.focal_px / disparity[valid]
    in_range = (values >= config.min_depth) & (values <= config.max_depth)
    indices = np.nonzero(valid)
    selected = (indices[0][in_range], indices[1][in_range])
    depth[selected] = values[in_range].astype(np.float32)
    return depth


def estimate_epipolar_drift(
    left_rect: ImageArray, right_rect: ImageArray
) -> float | None:
    """Return median vertical mismatch of matched rectified features, or None."""
    left_gray = _to_gray(left_rect)
    right_gray = _to_gray(right_rect)
    orb = cv2.ORB_create(nfeatures=400)
    left_keypoints, left_desc = orb.detectAndCompute(left_gray, None)
    right_keypoints, right_desc = orb.detectAndCompute(right_gray, None)
    if left_desc is None or right_desc is None:
        return None
    matches = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(left_desc, right_desc, k=2)
    good = [
        pair[0]
        for pair in matches
        if len(pair) == 2 and pair[0].distance < 0.75 * pair[1].distance
    ]
    if len(good) < 8:
        return None
    vertical = [
        abs(
            left_keypoints[match.queryIdx].pt[1]
            - right_keypoints[match.trainIdx].pt[1]
        )
        for match in good
    ]
    return round(float(np.median(vertical)), 3)


def compute_disparity(
    left_rect: ImageArray, right_rect: ImageArray, *, config: StereoConfig | None = None
) -> np.ndarray:
    """Compute float32 disparity in pixels (0 marks invalid matches)."""
    settings = config or StereoConfig()
    left_gray = _to_gray(left_rect)
    right_gray = _to_gray(right_rect)
    if left_gray.shape != right_gray.shape:
        raise ValueError("Rectified stereo pair dimensions must match.")
    if (
        left_gray.shape[1]
        <= settings.min_disparity + settings.num_disparities + settings.block_size // 2
    ):
        raise ValueError(
            "Frame width is too small for the configured disparity range and "
            "block size; reduce num_disparities or block_size."
        )
    block = settings.block_size
    matcher = cv2.StereoSGBM_create(
        minDisparity=settings.min_disparity,
        numDisparities=settings.num_disparities,
        blockSize=block,
        P1=8 * 3 * block * block,
        P2=32 * 3 * block * block,
        disp12MaxDiff=settings.disp12_max_diff,
        uniquenessRatio=settings.uniqueness_ratio,
        speckleWindowSize=settings.speckle_window_size,
        speckleRange=settings.speckle_range,
    )
    raw = matcher.compute(left_gray, right_gray).astype(np.float32) / 16.0
    return np.where(raw > settings.invalid_disparity_threshold, raw, 0.0)


def analyze_stereo_pair(
    left: ImageArray,
    right: ImageArray,
    *,
    config: StereoConfig | None = None,
    calibration: StereoCalibration | None = None,
) -> StereoResult:
    """Rectify if calibrated, compute disparity and depth, and report validity."""
    started = time.perf_counter()
    settings = config or StereoConfig()
    if calibration is not None:
        left_rect, right_rect, _ = rectify_stereo_pair(left, right, calibration)
    else:
        left_rect, right_rect = left, right
        if left.shape[:2] != right.shape[:2]:
            raise ValueError("Stereo pair dimensions must match.")
    disparity = compute_disparity(left_rect, right_rect, config=settings)
    depth = disparity_to_depth(disparity, settings)
    valid_mask = np.isfinite(depth)
    drift = estimate_epipolar_drift(left_rect, right_rect)
    elapsed_ms = (time.perf_counter() - started) * 1000
    return StereoResult(
        disparity=disparity,
        depth_m=depth,
        valid_mask=valid_mask,
        invalid_pct=round(100.0 * float(np.mean(~valid_mask)), 3),
        mean_valid_depth_m=(
            round(float(depth[valid_mask].mean()), 4)
            if np.any(valid_mask)
            else None
        ),
        drift_px=drift,
        drift_within_tolerance=(
            drift is not None and drift <= settings.calibration_tolerance_px
        ),
        rectified_left=left_rect,
        rectified_right=right_rect,
        processing_ms=round(elapsed_ms, 3),
    )


def evaluate_depth(
    result: StereoResult,
    known_depth_m: float,
    *,
    roi: tuple[int, int, int, int] | None = None,
) -> dict[str, float | int | None]:
    """Measure error against a known reference distance in valid ROI pixels."""
    if known_depth_m <= 0:
        raise ValueError("known_depth_m must be positive.")
    height, width = result.depth_m.shape
    if roi is None:
        x0, y0, x1, y1 = 0, 0, width, height
    else:
        x0, y0, x1, y1 = roi
        if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
            raise ValueError("roi is outside the depth map.")
    depth = result.depth_m[y0:y1, x0:x1]
    valid = np.isfinite(depth)
    sample_count = int(np.count_nonzero(valid))
    if not sample_count:
        return {
            "expected_depth_m": known_depth_m,
            "samples": 0,
            "valid_coverage_pct": 0.0,
            "mae_m": None,
            "median_abs_error_m": None,
            "relative_error_pct": None,
            "mean_predicted_depth_m": None,
        }
    errors = np.abs(depth[valid] - known_depth_m)
    return {
        "expected_depth_m": known_depth_m,
        "samples": sample_count,
        "valid_coverage_pct": round(100.0 * sample_count / depth.size, 3),
        "mae_m": round(float(errors.mean()), 4),
        "median_abs_error_m": round(float(np.median(errors)), 4),
        "relative_error_pct": round(
            100.0 * float(errors.mean()) / known_depth_m, 3
        ),
        "mean_predicted_depth_m": round(float(depth[valid].mean()), 4),
    }
