"""Sparse Lucas–Kanade and dense Farneback optical flow for frame pairs."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import cv2
import numpy as np

from cve1.image_io import ImageArray

MAX_VECTORS = 2000
VISUALIZATION_STRIDE = 24


def _odd_int_in_range(value: object, low: int, high: int) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, int)
        and low <= value <= high
        and value % 2 == 1
    )


@dataclass(frozen=True)
class MotionConfig:
    """Feature, pyramid, ROI, and filtering settings for optical flow."""

    max_corners: int = 100
    quality_level: float = 0.01
    min_distance: float = 10.0
    lk_window: int = 15
    lk_max_levels: int = 2
    farneback_pyr_scale: float = 0.5
    farneback_levels: int = 3
    farneback_window: int = 15
    farneback_iterations: int = 3
    min_flow_magnitude: float = 1.0
    roi: tuple[int, int, int, int] | None = None  # x0, y0, x1, y1
    fps: float = 30.0

    def __post_init__(self) -> None:
        if not 1 <= self.max_corners <= MAX_VECTORS:
            raise ValueError(f"max_corners must be between 1 and {MAX_VECTORS}.")
        if not 0.001 <= self.quality_level <= 1.0:
            raise ValueError("quality_level must be between 0.001 and 1.")
        if self.min_distance <= 0 or self.min_flow_magnitude < 0:
            raise ValueError(
                "min_distance must be positive and magnitude non-negative."
            )
        if not _odd_int_in_range(self.lk_window, 3, 51):
            raise ValueError("lk_window must be an odd integer from 3 to 51.")
        if not 0 <= self.lk_max_levels <= 8:
            raise ValueError("lk_max_levels must be between 0 and 8.")
        if not 0.1 <= self.farneback_pyr_scale < 1.0:
            raise ValueError("farneback_pyr_scale must be in [0.1, 1).")
        for name in ("farneback_levels", "farneback_iterations"):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not 1 <= value <= 10
            ):
                raise ValueError(f"{name} must be between 1 and 10.")
        if not _odd_int_in_range(self.farneback_window, 3, 51):
            raise ValueError("farneback_window must be an odd integer from 3 to 51.")
        if not math.isfinite(self.fps) or self.fps <= 0:
            raise ValueError("fps must be positive and finite.")
        if self.roi is not None:
            x0, y0, x1, y1 = self.roi
            if not (0 <= x0 < x1 and 0 <= y0 < y1):
                raise ValueError("roi must be (x0, y0, x1, y1) with x0<x1 and y0<y1.")


@dataclass(frozen=True)
class SparseTrack:
    """One tracked feature with start/end position and displacement."""

    start: tuple[float, float]
    end: tuple[float, float]
    dx: float
    dy: float
    magnitude: float
    angle_deg: float


@dataclass(frozen=True)
class MotionResult:
    """Sparse/dense flow, vector overlay, and descriptive motion statistics."""

    sparse: tuple[SparseTrack, ...]
    dense: np.ndarray
    vector_image: np.ndarray
    active_corners: int
    mean_magnitude: float
    median_magnitude: float
    p95_magnitude: float
    dense_mean: tuple[float, float]
    processing_ms: float
    estimated_fps: float


def _to_gray(image: ImageArray) -> np.ndarray:
    if image.dtype != np.uint8 or image.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    if image.ndim == 2:
        return image
    if image.shape[2] != 3:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def _roi_mask(
    shape: tuple[int, ...], roi: tuple[int, int, int, int] | None
) -> np.ndarray:
    mask = np.full(shape, 255, dtype=np.uint8)
    if roi is not None:
        x0, y0, x1, y1 = roi
        if x1 > shape[1] or y1 > shape[0]:
            raise ValueError("roi exceeds frame dimensions.")
        mask[:] = 0
        mask[y0:y1, x0:x1] = 255
    return mask


def sparse_lk_flow(
    prev_gray: np.ndarray, next_gray: np.ndarray, *, config: MotionConfig | None = None
) -> tuple[SparseTrack, ...]:
    """Track high-response features with pyramidal Lucas–Kanade."""
    settings = config or MotionConfig()
    if prev_gray.shape != next_gray.shape:
        raise ValueError("Frame pair dimensions must match.")
    mask = _roi_mask(prev_gray.shape, settings.roi)
    features = cv2.goodFeaturesToTrack(
        prev_gray,
        maxCorners=settings.max_corners,
        qualityLevel=settings.quality_level,
        minDistance=settings.min_distance,
        mask=mask,
    )
    if features is None or len(features) == 0:
        return ()
    criteria = (
        cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT,
        30,
        0.01,
    )
    next_points, status, _ = cv2.calcOpticalFlowPyrLK(
        prev_gray,
        next_gray,
        features,
        None,
        winSize=(settings.lk_window, settings.lk_window),
        maxLevel=settings.lk_max_levels,
        criteria=criteria,
    )
    if next_points is None or status is None:
        return ()
    tracks: list[SparseTrack] = []
    for old, new, ok in zip(
        features.reshape(-1, 2),
        next_points.reshape(-1, 2),
        status.ravel(),
        strict=True,
    ):
        if not ok:
            continue
        dx, dy = float(new[0] - old[0]), float(new[1] - old[1])
        magnitude = math.hypot(dx, dy)
        if magnitude < settings.min_flow_magnitude:
            continue
        tracks.append(
            SparseTrack(
                start=(round(float(old[0]), 2), round(float(old[1]), 2)),
                end=(round(float(new[0]), 2), round(float(new[1]), 2)),
                dx=round(dx, 3),
                dy=round(dy, 3),
                magnitude=round(magnitude, 3),
                angle_deg=round(math.degrees(math.atan2(dy, dx)), 2),
            )
        )
    return tuple(tracks)


def dense_farneback_flow(
    prev_gray: np.ndarray, next_gray: np.ndarray, *, config: MotionConfig | None = None
) -> np.ndarray:
    """Compute a dense H x W x 2 float32 flow field with Farneback's method."""
    settings = config or MotionConfig()
    if prev_gray.shape != next_gray.shape:
        raise ValueError("Frame pair dimensions must match.")
    return cv2.calcOpticalFlowFarneback(
        prev_gray,
        next_gray,
        None,
        settings.farneback_pyr_scale,
        settings.farneback_levels,
        settings.farneback_window,
        settings.farneback_iterations,
        5,
        1.2,
        0,
    )


def visualize_flow(
    frame: ImageArray,
    tracks: tuple[SparseTrack, ...],
    *,
    dense: np.ndarray | None = None,
    stride: int = VISUALIZATION_STRIDE,
) -> np.ndarray:
    """Draw sparse arrows and an optional sampled dense grid on a frame copy."""
    if frame.dtype != np.uint8 or frame.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    canvas = (
        cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR) if frame.ndim == 2 else frame.copy()
    )
    if dense is not None:
        height, width = dense.shape[:2]
        for y in range(stride // 2, height, stride):
            for x in range(stride // 2, width, stride):
                dx, dy = float(dense[y, x, 0]), float(dense[y, x, 1])
                if math.hypot(dx, dy) < 0.5:
                    continue
                cv2.arrowedLine(
                    canvas,
                    (x, y),
                    (round(x + dx), round(y + dy)),
                    (255, 180, 0),
                    1,
                    tipLength=0.3,
                )
    for track in tracks:
        cv2.arrowedLine(
            canvas,
            (round(track.start[0]), round(track.start[1])),
            (round(track.end[0]), round(track.end[1])),
            (0, 255, 0),
            1,
            tipLength=0.35,
        )
    return canvas


def analyze_frame_pair(
    prev: ImageArray,
    next_frame: ImageArray,
    *,
    config: MotionConfig | None = None,
    dense: bool = True,
) -> MotionResult:
    """Estimate sparse and optional dense flow and summarize magnitudes."""
    started = time.perf_counter()
    settings = config or MotionConfig()
    prev_gray = _to_gray(prev)
    next_gray = _to_gray(next_frame)
    if prev_gray.shape != next_gray.shape:
        raise ValueError("Frame pair dimensions must match.")
    tracks = sparse_lk_flow(prev_gray, next_gray, config=settings)
    flow = (
        dense_farneback_flow(prev_gray, next_gray, config=settings)
        if dense
        else np.zeros((*prev_gray.shape, 2), dtype=np.float32)
    )
    overlay = visualize_flow(next_frame, tracks, dense=flow if dense else None)
    magnitudes = np.array([track.magnitude for track in tracks], dtype=np.float64)
    mean_magnitude = float(magnitudes.mean()) if magnitudes.size else 0.0
    median_magnitude = float(np.median(magnitudes)) if magnitudes.size else 0.0
    p95_magnitude = float(np.percentile(magnitudes, 95)) if magnitudes.size else 0.0
    mask = _roi_mask(prev_gray.shape, settings.roi).astype(bool)
    dense_mean = (
        (round(float(flow[mask, 0].mean()), 3), round(float(flow[mask, 1].mean()), 3))
        if dense
        else (0.0, 0.0)
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    return MotionResult(
        sparse=tracks,
        dense=flow,
        vector_image=overlay,
        active_corners=len(tracks),
        mean_magnitude=round(mean_magnitude, 3),
        median_magnitude=round(median_magnitude, 3),
        p95_magnitude=round(p95_magnitude, 3),
        dense_mean=dense_mean,
        processing_ms=round(elapsed_ms, 3),
        estimated_fps=round(1000.0 / elapsed_ms, 2) if elapsed_ms > 0 else 0.0,
    )
