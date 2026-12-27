"""Offline tests for stereo disparity, depth conversion, and failure modes."""

import numpy as np
import pytest
from scripts.evaluate_stereo import (
    BASELINE_M,
    FOCAL_PX,
    KNOWN_DEPTH_M,
    OBSTACLE_INTERIOR_ROI,
    OBSTACLE_ROI,
    build_stereo_scene,
)

from cve1.stereo import (
    StereoCalibration,
    StereoConfig,
    analyze_stereo_pair,
    disparity_to_depth,
    estimate_epipolar_drift,
    evaluate_depth,
    rectify_stereo_pair,
)


def test_disparity_to_depth_and_invalid_mask():
    config = StereoConfig(
        baseline=BASELINE_M, focal_px=FOCAL_PX, min_depth=0.5, max_depth=5.0
    )
    disparity = np.array([[0.0, 1.0, 12.0, 40.0, 200.0]], dtype=np.float32)
    depth = disparity_to_depth(disparity, config)
    assert np.isnan(depth[0, 0]) and np.isnan(depth[0, 1])
    assert depth[0, 2] == pytest.approx(BASELINE_M * FOCAL_PX / 12.0, rel=1e-5)
    assert depth[0, 3] == pytest.approx(KNOWN_DEPTH_M, rel=1e-5)
    assert np.isnan(depth[0, 4])
    wrong_baseline = disparity_to_depth(
        disparity,
        StereoConfig(
            baseline=0.24, focal_px=FOCAL_PX, min_depth=0.5, max_depth=10.0
        ),
    )
    assert wrong_baseline[0, 3] == pytest.approx(2 * KNOWN_DEPTH_M, rel=1e-5)


def test_known_obstacle_depth_and_invalid_regions():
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
    assert result.invalid_pct > 0
    assert result.drift_within_tolerance is True
    interior = evaluate_depth(result, KNOWN_DEPTH_M, roi=OBSTACLE_INTERIOR_ROI)
    full = evaluate_depth(result, KNOWN_DEPTH_M, roi=OBSTACLE_ROI)
    assert interior["relative_error_pct"] < 5.0
    assert interior["median_abs_error_m"] == pytest.approx(0.0, abs=0.02)
    assert full["relative_error_pct"] >= interior["relative_error_pct"]
    assert np.isnan(result.depth_m[~result.valid_mask]).all()


def test_calibration_rectification_and_drift_detection():
    size = (320, 240)
    calibration = StereoCalibration(
        camera_matrix=np.array([[420.0, 0, 160.0], [0, 420.0, 120.0], [0, 0, 1.0]]),
        dist_coeffs=np.zeros((1, 5)),
        rotation=np.eye(3),
        translation=np.array([-0.12, 0.0, 0.0]),
        image_size=size,
    )
    scene = build_stereo_scene()
    left_rect, right_rect, Q = rectify_stereo_pair(
        scene["left"], scene["right"], calibration
    )
    assert left_rect.shape == right_rect.shape == (240, 320, 3)
    assert Q.shape == (4, 4)
    aligned_drift = estimate_epipolar_drift(left_rect, right_rect)
    assert aligned_drift is not None and aligned_drift <= 1.0
    drifted = np.roll(right_rect, 6, axis=0)
    drift_px = estimate_epipolar_drift(left_rect, drifted)
    assert drift_px is not None and drift_px >= 4.0


def test_empty_evaluation_and_invalid_config():
    config = StereoConfig(num_disparities=16, block_size=3)
    blank = np.full((80, 100, 3), 100, dtype=np.uint8)
    result = analyze_stereo_pair(blank, blank, config=config)
    metrics = evaluate_depth(result, 1.0)
    assert metrics["samples"] == 0
    assert metrics["mae_m"] is None
    assert np.isnan(result.depth_m).all()
    with pytest.raises(ValueError, match="too small"):
        analyze_stereo_pair(blank[:20, :14], blank[:20, :14], config=config)
    with pytest.raises(ValueError, match="baseline"):
        StereoConfig(baseline=0)
    with pytest.raises(ValueError, match="num_disparities"):
        StereoConfig(num_disparities=30)
    with pytest.raises(ValueError, match="block_size"):
        StereoConfig(block_size=6)
    with pytest.raises(ValueError, match="min_depth"):
        StereoConfig(min_depth=5.0, max_depth=2.0)
