"""Offline tests for visual odometry, triangulation, and loop closure."""

import cv2
import numpy as np
import pytest

from cve1.vo import (
    DEFAULT_K,
    VOConfig,
    _check_loop_closure,
    estimate_relative_pose,
    evaluate_trajectory,
    extract_and_match,
    run_visual_odometry,
    visualize_map,
)


def make_scene(*, seed: int = 2026):
    rng = np.random.default_rng(seed)
    points = np.column_stack(
        [
            rng.uniform(-1.6, 1.6, 450),
            rng.uniform(-1.0, 1.0, 450),
            rng.uniform(2.2, 6.0, 450),
        ]
    )
    colors = [(int(c), int(rng.integers(80, 255)), int(rng.integers(80, 255)))
              for c in rng.integers(80, 255, 450)]
    return points, colors


def render_frame(
    pose_rotation: np.ndarray,
    translation: np.ndarray,
    points: np.ndarray,
    colors: list[tuple[int, int, int]],
    *,
    blur: bool = False,
    low_texture: bool = False,
) -> np.ndarray:
    canvas = np.full((360, 480, 3), 35, dtype=np.uint8)
    if low_texture:
        return cv2.GaussianBlur(canvas, (0, 0), 3) if blur else canvas
    camera_points = (points - translation.reshape(1, 3)) @ pose_rotation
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
    return cv2.GaussianBlur(canvas, (0, 0), 10) if blur else canvas


def make_trajectory(frames: int = 8) -> list[tuple[np.ndarray, np.ndarray]]:
    poses = []
    for i in range(frames):
        rotation, _ = cv2.Rodrigues(np.array([0.0, 0.005 * i, 0.0]))
        poses.append(
            (rotation, np.array([0.04 * i, 0.0, 0.06 * i], dtype=np.float64))
        )
    return poses


def test_odometry_chains_poses_and_triangulates_map():
    points, colors = make_scene()
    poses = make_trajectory(8)
    frames = [
        render_frame(R, t, points, colors) for R, t in poses
    ]
    config = VOConfig(min_inliers=8, scale=0.072)
    result = run_visual_odometry(frames, config=config)
    assert len(result.poses) == 8
    assert result.failed_frames < len(frames) - 1
    assert len(result.points_3d) > 20
    assert result.mean_reprojection_error < 2.0
    truth = [t for _, t in poses]
    metrics = evaluate_trajectory(result, truth)
    assert metrics["aligned_rmse"] < 0.15
    assert metrics["scale_factor"] > 0
    assert metrics["map_points"] == len(result.points_3d)
    overlay = visualize_map(result, width=240, height=180)
    assert overlay.shape == (180, 240, 3)


def test_scale_ambiguity_and_failure_modes():
    points, colors = make_scene()
    frames = [
        render_frame(R, t, points, colors) for R, t in make_trajectory(5)
    ]
    unit = run_visual_odometry(frames, config=VOConfig(scale=1.0))
    doubled = run_visual_odometry(frames, config=VOConfig(scale=2.0))
    if unit.failed_frames == 0 and doubled.failed_frames == 0:
        assert doubled.poses[-1].translation[0] == pytest.approx(
            2 * unit.poses[-1].translation[0], rel=1e-6
        )
    blank = [np.full((360, 480, 3), 60, dtype=np.uint8) for _ in range(4)]
    low = run_visual_odometry(blank, config=VOConfig(min_inliers=8))
    assert low.failed_frames == 3
    assert len(low.points_3d) == 0
    blurred = [
        render_frame(R, t, points, colors, blur=True) for R, t in make_trajectory(4)
    ]
    blurred_result = run_visual_odometry(blurred, config=VOConfig(min_inliers=12))
    assert blurred_result.failed_frames > 0


def test_loop_closure_check_and_validation():
    points, colors = make_scene()
    first = render_frame(np.eye(3), np.zeros(3), points, colors)
    shifted = render_frame(np.eye(3), np.array([0.04, 0.0, 0.06]), points, colors)
    pts1, pts2, _ = extract_and_match(first, shifted)
    relative = estimate_relative_pose(pts1, pts2)
    assert relative is not None and relative.reprojection_error < 2.0
    loop = _check_loop_closure(first, shifted, VOConfig())
    assert loop is not None
    assert estimate_relative_pose(pts1, pts1) is None  # degenerate zero parallax
    with pytest.raises(ValueError, match="camera_matrix"):
        VOConfig(camera_matrix=np.eye(2))
    with pytest.raises(ValueError, match="scale"):
        VOConfig(scale=-1)
    with pytest.raises(ValueError, match="At least two frames"):
        run_visual_odometry([first])
