"""Offline tests for sparse and dense optical flow on synthetic frame pairs."""

import cv2
import numpy as np
import pytest

from cve1.motion import (
    MotionConfig,
    analyze_frame_pair,
    dense_farneback_flow,
    sparse_lk_flow,
    visualize_flow,
)


def textured_frame(
    *, shift_x: int = 0, shift_y: int = 0, blur: bool = False
) -> np.ndarray:
    rng = np.random.default_rng(2026)
    base = rng.integers(30, 220, size=(180, 240), dtype=np.uint8)
    matrix = np.float32([[1, 0, shift_x], [0, 1, shift_y]])
    frame = cv2.warpAffine(base, matrix, (240, 180), borderMode=cv2.BORDER_CONSTANT)
    if blur:
        frame = cv2.GaussianBlur(frame, (0, 0), 4)
    return cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)


def test_translating_texture_recovers_known_displacement():
    prev = textured_frame()
    next_frame = textured_frame(shift_x=6)
    original = next_frame.copy()
    result = analyze_frame_pair(prev, next_frame, config=MotionConfig(max_corners=80))
    assert np.array_equal(next_frame, original)
    assert result.active_corners > 10
    assert result.median_magnitude == pytest.approx(6.0, abs=0.6)
    assert result.dense_mean[0] == pytest.approx(6.0, abs=1.0)
    assert result.vector_image.shape == prev.shape
    assert result.estimated_fps > 0
    assert result.dense.shape == (180, 240, 2)
    assert visualize_flow(prev, result.sparse).shape == prev.shape


def test_low_texture_occlusion_and_blur_are_visible_not_fabricated():
    blank = np.full((100, 120, 3), 60, dtype=np.uint8)
    shifted_blank = np.full((100, 120, 3), 60, dtype=np.uint8)
    low = analyze_frame_pair(blank, shifted_blank, dense=False)
    assert low.active_corners == 0
    assert low.median_magnitude == 0.0
    assert sparse_lk_flow(blank[:, :, 0], shifted_blank[:, :, 0]) == ()

    sharp_prev = textured_frame()
    sharp_next = textured_frame(shift_x=4)
    occlusion = sharp_next.copy()
    occlusion[:, 120:] = occlusion[:, :1]  # right half loses its texture
    occluded = analyze_frame_pair(
        sharp_prev, occlusion, config=MotionConfig(roi=(120, 0, 240, 180))
    )
    assert occluded.active_corners < analyze_frame_pair(
        sharp_prev, sharp_next, config=MotionConfig(roi=(120, 0, 240, 180))
    ).active_corners

    blurred_prev = cv2.GaussianBlur(sharp_prev, (0, 0), 4)
    blurred_next = cv2.GaussianBlur(sharp_next, (0, 0), 4)
    sharp = analyze_frame_pair(sharp_prev, sharp_next, dense=False)
    blurred = analyze_frame_pair(blurred_prev, blurred_next, dense=False)
    assert blurred.active_corners <= sharp.active_corners


def test_large_displacement_and_camera_motion():
    prev = textured_frame()
    far = textured_frame(shift_x=60)
    large = analyze_frame_pair(
        prev,
        far,
        config=MotionConfig(lk_max_levels=0, min_flow_magnitude=0.0),
    )
    assert np.isfinite(large.mean_magnitude)
    assert large.processing_ms >= 0
    dense = dense_farneback_flow(prev[:, :, 0], far[:, :, 0])
    assert np.isfinite(dense).all()


def test_roi_bounds_and_invalid_config():
    prev = textured_frame()
    next_frame = textured_frame(shift_y=4)
    restricted = analyze_frame_pair(
        prev, next_frame, config=MotionConfig(roi=(0, 0, 80, 80))
    )
    assert all(
        0 <= track.start[0] < 80 and 0 <= track.start[1] < 80
        for track in restricted.sparse
    )
    with pytest.raises(ValueError, match="roi exceeds"):
        analyze_frame_pair(prev, next_frame, config=MotionConfig(roi=(0, 0, 500, 500)))
    with pytest.raises(ValueError, match="dimensions must match"):
        analyze_frame_pair(prev, np.zeros((10, 10, 3), dtype=np.uint8))
    with pytest.raises(ValueError, match="lk_window"):
        MotionConfig(lk_window=14)
    with pytest.raises(ValueError, match="fps"):
        MotionConfig(fps=0)
