"""Offline tests for checkerboard calibration, undistortion, and rectification."""

import cv2
import numpy as np
import pytest
from scripts.evaluate_calibration import BOARD_COLS, BOARD_ROWS, build_calibration_views

from cve1.calibration import (
    CalibrationConfig,
    calibrate_camera,
    find_checkerboard_corners,
    measure_distance,
    rectify_document,
    undistort_image,
)


def config(**kwargs) -> CalibrationConfig:
    return CalibrationConfig(board_size=(BOARD_COLS, BOARD_ROWS), **kwargs)


def test_find_corners_and_calibrate_recover_low_reprojection_error():
    views = build_calibration_views(config=config())
    corners = find_checkerboard_corners(views[0], config=config())
    assert corners.shape[0] == BOARD_COLS * BOARD_ROWS
    result = calibrate_camera(views, config=config())
    assert result.views_used == 6
    assert result.reprojection_error < 1.0
    assert len(result.per_view_errors) == 6
    assert np.mean(result.per_view_errors) == pytest.approx(
        result.reprojection_error, abs=0.05
    )
    assert 300 < result.camera_matrix[0, 0] < 550
    assert result.square_size == 1.0 and result.square_unit == "cm"
    undistorted = undistort_image(views[0], result)
    assert undistorted.shape == views[0].shape
    assert not np.array_equal(undistorted, views[0])


def test_calibration_rejects_insufficient_views_blur_and_bad_sizes():
    views = build_calibration_views(config=config())
    with pytest.raises(ValueError, match="between 3 and 20"):
        calibrate_camera(views[:2], config=config())
    mismatched = views[:3] + [cv2.resize(views[0], (240, 180))] + views[4:6]
    with pytest.raises(ValueError, match="same dimensions"):
        calibrate_camera(mismatched, config=config())
    blurred = [cv2.GaussianBlur(view, (0, 0), 6) for view in views]
    with pytest.raises(ValueError, match="not detected|blur"):
        calibrate_camera(blurred, config=config())
    blank = np.zeros((360, 480, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match="not detected"):
        find_checkerboard_corners(blank, config=config())


def test_square_size_units_scale_extrinsics_and_measurement():
    views = build_calibration_views(config=config())
    metres = calibrate_camera(views, config=config(square_size=0.01, square_unit="m"))
    centimetres = calibrate_camera(
        views, config=config(square_size=1.0, square_unit="cm")
    )
    assert metres.square_unit == "m"
    assert metres.tvecs[0][2] / centimetres.tvecs[0][2] == pytest.approx(
        0.01, rel=0.05
    )


def test_rectification_and_unit_measurement():
    page = np.full((120, 200, 3), 240, dtype=np.uint8)
    source = np.float32([[0, 0], [199, 0], [199, 119], [0, 119]])
    quad = np.float32([[40, 20], [190, 35], [175, 160], [25, 140]])
    matrix = cv2.getPerspectiveTransform(source, quad)
    scene = cv2.warpPerspective(page, matrix, (240, 200))
    # Unordered corners still resolve to TL, TR, BR, BL.
    rectified = rectify_document(
        scene,
        [(175, 160), (25, 140), (40, 20), (190, 35)],
        output_size=(200, 120),
    )
    assert rectified.shape == (120, 200, 3)
    assert np.mean(rectified) > 200
    measurement = measure_distance(
        (20.0, 60.0), (100.0, 60.0), pixels_per_unit=8.0, unit="cm"
    )
    assert measurement["value"] == 10.0
    assert measurement["unit"] == "cm"
    with pytest.raises(ValueError, match="convex|degenerate"):
        rectify_document(scene, [(10, 10), (20, 10), (30, 10), (40, 10)])
    with pytest.raises(ValueError, match="four corners"):
        rectify_document(scene, [(10, 10), (20, 10), (30, 10)])
    with pytest.raises(ValueError, match="pixels_per_unit"):
        measure_distance((0, 0), (1, 1), pixels_per_unit=0, unit="cm")


def test_invalid_calibration_config():
    with pytest.raises(ValueError, match="board_size"):
        CalibrationConfig(board_size=(2, 6))
    with pytest.raises(ValueError, match="square_size"):
        CalibrationConfig(square_size=0)
    with pytest.raises(ValueError, match="square_unit"):
        CalibrationConfig(square_unit=" ")
    with pytest.raises(ValueError, match="subpix_window"):
        CalibrationConfig(subpix_window=10)
