"""Monocular visual odometry, sparse triangulation, and loop-closure pose graph."""

from __future__ import annotations

import math
import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace

import cv2
import numpy as np

from cve1.image_io import ImageArray

DEFAULT_K = np.array([[400.0, 0.0, 240.0], [0.0, 400.0, 180.0], [0.0, 0.0, 1.0]])


@dataclass(frozen=True)
class VOConfig:
    """Calibration, feature matching, mapping, and loop-closure settings."""

    camera_matrix: np.ndarray = field(
        default_factory=lambda: DEFAULT_K.copy()
    )
    dist_coeffs: np.ndarray = field(
        default_factory=lambda: np.zeros((1, 5), dtype=np.float64)
    )
    max_features: int = 1200
    match_ratio: float = 0.75
    min_inliers: int = 8
    ransac_reproj_threshold: float = 1.0
    scale: float | None = None  # metres per unit translation; None = unit scale
    max_map_points: int = 4000
    keyframe_stride: int = 3
    loop_closure_distance: float = 0.75
    loop_inlier_ratio: float = 0.55

    def __post_init__(self) -> None:
        if self.camera_matrix.shape != (3, 3):
            raise ValueError("camera_matrix must be 3x3.")
        if self.dist_coeffs.shape not in ((5,), (1, 5)):
            raise ValueError("dist_coeffs must contain five values.")
        if not 2 <= self.max_features <= 5000:
            raise ValueError("max_features must be between 2 and 5000.")
        if not 0.3 <= self.match_ratio <= 1.0:
            raise ValueError("match_ratio must be between 0.3 and 1.")
        if self.min_inliers < 5:
            raise ValueError("min_inliers must be at least 5.")
        if self.ransac_reproj_threshold <= 0:
            raise ValueError("ransac_reproj_threshold must be positive.")
        if self.scale is not None and (
            not math.isfinite(self.scale) or self.scale <= 0
        ):
            raise ValueError("scale must be positive and finite.")
        if self.max_map_points < 1 or self.keyframe_stride < 1:
            raise ValueError("max_map_points and keyframe_stride must be positive.")
        if self.loop_closure_distance <= 0 or not 0.0 <= self.loop_inlier_ratio <= 1.0:
            raise ValueError("invalid loop-closure thresholds.")


@dataclass(frozen=True)
class Pose:
    """World pose of one frame with observation quality metadata."""

    frame: int
    rotation: np.ndarray
    translation: np.ndarray
    inliers: int
    reprojection_error: float
    tracking_ok: bool


@dataclass(frozen=True)
class RelativePose:
    """Rotation, translation, inlier mask, and reprojection error for one pair."""

    rotation: np.ndarray
    translation: np.ndarray
    inlier_mask: np.ndarray
    reprojection_error: float
    match_inlier_ratio: float = 0.0


@dataclass(frozen=True)
class VOResult:
    """Chained poses, capped sparse map, loop closures, and runtime."""

    poses: tuple[Pose, ...]
    points_3d: np.ndarray
    loop_closures: tuple[tuple[int, int], ...]
    mean_reprojection_error: float
    trajectory_length: float
    processing_ms: float
    failed_frames: int
    scale: float | None


def _to_gray(image: ImageArray) -> np.ndarray:
    if image.dtype != np.uint8 or image.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    if image.ndim == 2:
        return image
    if image.shape[2] != 3:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def _undistort(image: np.ndarray, config: VOConfig) -> np.ndarray:
    if np.allclose(config.dist_coeffs, 0):
        return image
    return cv2.undistort(image, config.camera_matrix, config.dist_coeffs)


def extract_and_match(
    first: np.ndarray, second: np.ndarray, *, config: VOConfig | None = None
) -> tuple[np.ndarray, np.ndarray, list[cv2.KeyPoint]]:
    """Return ratio-test matched points and keypoints from the first frame."""
    settings = config or VOConfig()
    orb = cv2.ORB_create(nfeatures=settings.max_features)
    kp1, desc1 = orb.detectAndCompute(first, None)
    kp2, desc2 = orb.detectAndCompute(second, None)
    if desc1 is None or desc2 is None or len(desc2) < 2:
        return (
            np.empty((0, 2), dtype=np.float64),
            np.empty((0, 2), dtype=np.float64),
            [],
        )
    pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(desc1, desc2, k=2)
    good = [
        pair[0]
        for pair in pairs
        if len(pair) == 2 and pair[0].distance < settings.match_ratio * pair[1].distance
    ]
    good.sort(key=lambda item: item.distance)
    pts1 = np.float64([kp1[match.queryIdx].pt for match in good])
    pts2 = np.float64([kp2[match.trainIdx].pt for match in good])
    return pts1, pts2, kp1


def _reprojection_error(
    pts1: np.ndarray, pts2: np.ndarray, rotation: np.ndarray, translation: np.ndarray,
    camera_matrix: np.ndarray,
) -> float:
    first = np.float32(pts1.reshape(-1, 1, 2))
    second = np.float32(pts2.reshape(-1, 1, 2))
    projection1 = np.hstack([np.eye(3), np.zeros((3, 1))])
    projection2 = np.hstack([rotation, translation.reshape(3, 1)])
    homogeneous = cv2.triangulatePoints(
        camera_matrix @ projection1, camera_matrix @ projection2, first, second
    )
    points_3d = (homogeneous[:3] / homogeneous[3]).T
    projected1, _ = cv2.projectPoints(
        points_3d, np.zeros(3), np.zeros(3), camera_matrix, None
    )
    projected2, _ = cv2.projectPoints(
        points_3d, cv2.Rodrigues(rotation)[0], translation, camera_matrix, None
    )
    err1 = np.linalg.norm(first.reshape(-1, 2) - projected1.reshape(-1, 2), axis=1)
    err2 = np.linalg.norm(second.reshape(-1, 2) - projected2.reshape(-1, 2), axis=1)
    return round(float(np.mean(err1 + err2) / 2), 4)


def estimate_relative_pose(
    pts1: np.ndarray, pts2: np.ndarray, *, config: VOConfig | None = None
) -> RelativePose | None:
    """Estimate R, t from 2D correspondences using a RANSAC essential matrix."""
    settings = config or VOConfig()
    if len(pts1) < settings.min_inliers:
        return None
    if float(np.median(np.linalg.norm(pts2 - pts1, axis=1))) < 0.5:
        return None  # no parallax: essential matrix is degenerate
    cv2.setRNGSeed(20261226)  # deterministic RANSAC sampling
    try:
        essential = cv2.findEssentialMat(
            np.float64(pts1),
            np.float64(pts2),
            settings.camera_matrix,
            method=cv2.RANSAC,
            prob=0.999,
            threshold=settings.ransac_reproj_threshold,
        )
        matrix = essential[0] if len(essential) == 2 else essential[1]
        inliers_raw = essential[1] if len(essential) == 2 else essential[2]
        if matrix is None or inliers_raw is None:
            return None
        inlier_mask = inliers_raw.ravel().astype(bool)
        if int(np.count_nonzero(inlier_mask)) < settings.min_inliers:
            return None
        _, rotation, translation, pose_mask = cv2.recoverPose(
            matrix, np.float64(pts1), np.float64(pts2), settings.camera_matrix
        )
    except cv2.error:
        return None
    valid = inlier_mask & pose_mask.ravel().astype(bool)
    if int(np.count_nonzero(valid)) < settings.min_inliers:
        return None
    translation = np.asarray(translation, dtype=np.float64).ravel()
    error = _reprojection_error(
        pts1[valid], pts2[valid], rotation, translation, settings.camera_matrix
    )
    return RelativePose(
        rotation,
        translation,
        valid,
        error,
        round(float(np.count_nonzero(inlier_mask)) / len(pts1), 4),
    )


def _triangulate_world_points(
    pts1: np.ndarray,
    pts2: np.ndarray,
    relative: RelativePose,
    prev_rotation: np.ndarray,
    prev_translation: np.ndarray,
    camera_matrix: np.ndarray,
) -> np.ndarray:
    first = np.float32(pts1.reshape(-1, 1, 2))
    second = np.float32(pts2.reshape(-1, 1, 2))
    projection1 = np.hstack([np.eye(3), np.zeros((3, 1))])
    projection2 = np.hstack([relative.rotation, relative.translation.reshape(3, 1)])
    homogeneous = cv2.triangulatePoints(
        camera_matrix @ projection1, camera_matrix @ projection2, first, second
    )
    local = (homogeneous[:3] / homogeneous[3]).T
    # Keep points in front of both cameras and within a sane depth range.
    rotated = local @ relative.rotation.T + relative.translation.reshape(1, 3)
    valid = (
        np.all(np.isfinite(local), axis=1)
        & (local[:, 2] > 0.1)
        & (local[:, 2] < 100.0)
        & (rotated[:, 2] > 0.1)
    )
    if not np.any(valid):
        return np.empty((0, 3), dtype=np.float64)
    world = local[valid] @ prev_rotation.T + prev_translation.reshape(1, 3)
    return world


def run_visual_odometry(
    frames: Iterable[ImageArray], *, config: VOConfig | None = None
) -> VOResult:
    """Chain relative poses, triangulate a sparse map, and detect loop closures."""
    started = time.perf_counter()
    settings = config or VOConfig()
    gray_frames = [_undistort(_to_gray(frame), settings) for frame in frames]
    if len(gray_frames) < 2:
        raise ValueError("At least two frames are required.")
    shape = gray_frames[0].shape
    if any(frame.shape != shape for frame in gray_frames):
        raise ValueError("All frames must share the same dimensions.")
    scale = settings.scale if settings.scale is not None else 1.0

    poses = [
        Pose(0, np.eye(3), np.zeros(3), 0, 0.0, True)
    ]
    map_points: list[np.ndarray] = []
    loop_closures: list[tuple[int, int]] = []
    errors: list[float] = []
    failed_frames = 0
    keyframe_indices: list[int] = [0]

    for index in range(1, len(gray_frames)):
        prev = poses[-1]
        pts1, pts2, _ = extract_and_match(
            gray_frames[index - 1], gray_frames[index], config=settings
        )
        relative = estimate_relative_pose(pts1, pts2, config=settings)
        if relative is None:
            failed_frames += 1
            poses.append(replace(prev, frame=index, tracking_ok=False))
            continue
        rotation = prev.rotation @ relative.rotation
        translation = prev.translation + prev.rotation @ (relative.translation * scale)
        poses.append(
            Pose(
                index,
                rotation,
                translation,
                int(np.count_nonzero(relative.inlier_mask)),
                relative.reprojection_error,
                True,
            )
        )
        errors.append(relative.reprojection_error)
        inlier_pts1 = pts1[relative.inlier_mask]
        inlier_pts2 = pts2[relative.inlier_mask]
        points = _triangulate_world_points(
            inlier_pts1,
            inlier_pts2,
            relative,
            prev.rotation,
            prev.translation,
            settings.camera_matrix,
        )
        if len(points):
            map_points.append(points)

        if index % settings.keyframe_stride == 0:
            keyframe_indices.append(index)
            for key in keyframe_indices[:-1]:
                if (
                    np.linalg.norm(poses[key].translation - translation)
                    > settings.loop_closure_distance
                ):
                    continue
                loop = _check_loop_closure(
                    gray_frames[key], gray_frames[index], settings
                )
                if loop is not None:
                    loop_closures.append((key, index))
                    _relax_translations(poses, key, index, loop)
                    break

    points_3d = (
        np.vstack(map_points)[: settings.max_map_points]
        if map_points
        else np.empty((0, 3), dtype=np.float64)
    )
    path_length = sum(
        float(np.linalg.norm(poses[i].translation - poses[i - 1].translation))
        for i in range(1, len(poses))
    )
    return VOResult(
        poses=tuple(poses),
        points_3d=points_3d,
        loop_closures=tuple(loop_closures),
        mean_reprojection_error=round(float(np.mean(errors)), 4) if errors else 0.0,
        trajectory_length=round(path_length, 4),
        processing_ms=round((time.perf_counter() - started) * 1000, 3),
        failed_frames=failed_frames,
        scale=settings.scale,
    )


def _check_loop_closure(
    first: np.ndarray, second: np.ndarray, config: VOConfig
) -> tuple[np.ndarray, np.ndarray] | None:
    pts1, pts2, _ = extract_and_match(first, second, config=config)
    relative = estimate_relative_pose(pts1, pts2, config=config)
    if relative is None:
        return None
    ratio = relative.match_inlier_ratio
    if ratio < config.loop_inlier_ratio:
        return None
    return relative.rotation, relative.translation


def _relax_translations(
    poses: list[Pose], start: int, end: int, loop: tuple[np.ndarray, np.ndarray]
) -> None:
    """Distribute a small loop-closure residual over translation edges."""
    rotation, translation = loop
    expected_shift = poses[start].rotation @ translation
    residual = (poses[start].translation + expected_shift) - poses[end].translation
    span = end - start
    for index in range(start + 1, end + 1):
        weight = (index - start) / span
        poses[index] = replace(
            poses[index], translation=poses[index].translation + weight * residual
        )


def _align_similarity(
    estimated: np.ndarray, ground_truth: np.ndarray
) -> tuple[float, np.ndarray, np.ndarray]:
    """Return optimal similarity scale, rotation, and translation (Umeyama)."""
    mean_e = estimated.mean(axis=0)
    mean_g = ground_truth.mean(axis=0)
    centered_e = estimated - mean_e
    centered_g = ground_truth - mean_g
    covariance = centered_g.T @ centered_e
    u, _, vt = np.linalg.svd(covariance)
    rotation = u @ vt
    if np.linalg.det(rotation) < 0:
        u[:, -1] *= -1
        rotation = u @ vt
    variance = float(np.sum(centered_e ** 2))
    scale = (
        float(np.trace(np.diag([1, 1, 1]) @ covariance @ rotation) / variance)
        if variance
        else 1.0
    )
    translation = mean_g - scale * rotation @ mean_e
    return scale, rotation, translation


def evaluate_trajectory(
    result: VOResult, ground_truth: Sequence[np.ndarray]
) -> dict[str, float | int]:
    """Compare estimated translations to ground truth after similarity alignment."""
    if len(ground_truth) != len(result.poses):
        raise ValueError("Ground truth length must match the number of poses.")
    estimated = np.array([pose.translation for pose in result.poses], dtype=np.float64)
    truth = np.array(
        [np.asarray(point, dtype=np.float64)[:3] for point in ground_truth]
    )
    scale, rotation, translation = _align_similarity(estimated, truth)
    aligned = scale * (estimated @ rotation.T) + translation
    errors = np.linalg.norm(aligned - truth, axis=1)
    return {
        "frames": len(result.poses),
        "aligned_rmse": round(float(np.sqrt(np.mean(errors ** 2))), 4),
        "aligned_max_error": round(float(errors.max()), 4),
        "drift_end": round(float(errors[-1]), 4),
        "scale_factor": round(scale, 4),
        "mean_reprojection_error_px": result.mean_reprojection_error,
        "map_points": int(len(result.points_3d)),
        "loop_closures": len(result.loop_closures),
        "failed_frames": result.failed_frames,
        "processing_ms": result.processing_ms,
    }


def visualize_map(
    result: VOResult, *, width: int = 480, height: int = 360
) -> np.ndarray:
    """Render a top-down (X, Z) trajectory and sparse map on a BGR canvas."""
    canvas = np.full((height, width, 3), 18, dtype=np.uint8)
    trajectory = np.array([pose.translation for pose in result.poses], dtype=np.float64)
    points = result.points_3d
    all_points = np.vstack([trajectory, points]) if len(points) else trajectory
    x_min, z_min = all_points[:, [0, 2]].min(axis=0)
    x_max, z_max = all_points[:, [0, 2]].max(axis=0)
    span = max(x_max - x_min, z_max - z_min, 1e-3)
    margin = 30

    def project(x: float, z: float) -> tuple[int, int]:
        px = margin + (x - x_min) / span * (width - 2 * margin)
        py = height - margin - (z - z_min) / span * (height - 2 * margin)
        return int(round(px)), int(round(py))

    for point in points[:: max(1, len(points) // 1500)]:
        cv2.circle(canvas, project(point[0], point[2]), 1, (90, 90, 220), -1)
    path = [project(point[0], point[2]) for point in trajectory]
    if len(path) >= 2:
        cv2.polylines(canvas, [np.array(path, np.int32)], False, (0, 240, 0), 2)
    for start, end in result.loop_closures:
        cv2.line(
            canvas, path[start], path[end], (0, 160, 255), 1, cv2.LINE_AA
        )
    cv2.putText(
        canvas,
        f"poses={len(path)} map={len(points)} loops={len(result.loop_closures)}",
        (10, 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (230, 230, 230),
        1,
        cv2.LINE_AA,
    )
    return canvas
