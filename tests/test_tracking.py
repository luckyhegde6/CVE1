"""Offline tests for deterministic multi-object tracking and MOT metrics."""

import pytest

from cve1.tracking import (
    Detection,
    TrackerConfig,
    box_iou,
    evaluate_tracking,
    run_tracking_sequence,
    visualize_tracks,
)


def box(x: float, y: float, w: float = 20.0, h: float = 12.0):
    return (x, y, x + w, y + h)


def straight_sequence(
    frames: int = 20,
) -> tuple[list[Detection], dict[int, list[Detection]]]:
    preds = [
        Detection(f, box(10.0 + 4 * f, 30.0), label="car-1") for f in range(frames)
    ]
    truth = {
        f: [Detection(f, box(10.0 + 4 * f, 30.0), label="car-1")]
        for f in range(frames)
    }
    return preds, truth


def test_iou_and_straight_tracking_metrics():
    assert box_iou(box(0, 0), box(0, 0)) == 1.0
    assert box_iou(box(0, 0), box(30, 0)) == 0.0
    preds, truth = straight_sequence()
    tracks = run_tracking_sequence(
        preds, config=TrackerConfig(min_hits=1, max_age=3)
    )
    ids = {track.track_id for frame in tracks for track in tracks[frame]}
    assert ids == {1}
    metrics = evaluate_tracking(tracks, truth)
    assert metrics["mota"] == 1.0
    assert metrics["idf1"] == 1.0
    assert metrics["hota"] == pytest.approx(1.0, abs=0.01)
    assert metrics["idsw"] == 0
    assert metrics["tp"] == 20 and metrics["fp"] == 0 and metrics["fn"] == 0


def test_occlusion_recovery_and_reentry_creates_new_id():
    preds: list[Detection] = []
    truth: dict[int, list[Detection]] = {}
    for frame in range(30):
        gt = Detection(frame, box(10.0 + 3 * frame, 20.0), label="car-1")
        truth[frame] = [gt]
        # Short occlusion (frames 10-13) recovers; long absence (20-27) does not.
        if 10 <= frame <= 13 or 20 <= frame <= 27:
            continue
        preds.append(gt)
    tracks = run_tracking_sequence(
        preds, config=TrackerConfig(min_hits=1, max_age=5, velocity_weight=0.5)
    )
    identity_by_frame = {
        frame: tracks[frame][0].track_id for frame in tracks if tracks[frame]
    }
    assert identity_by_frame[9] == identity_by_frame[14] == 1
    assert identity_by_frame[28] == 2


def test_duplicates_and_camera_motion():
    preds: list[Detection] = []
    truth: dict[int, list[Detection]] = {}
    for frame in range(12):
        first = box(10.0 + 2 * frame, 20.0, 18.0, 10.0)
        second = box(90.0 + 2 * frame, 20.0, 18.0, 10.0)
        truth[frame] = [
            Detection(frame, first, label="a"),
            Detection(frame, second, label="b"),
        ]
        preds.extend(truth[frame])
        preds.append(Detection(frame, first, confidence=0.9, label="a"))  # duplicate
    tracks = run_tracking_sequence(
        preds, config=TrackerConfig(min_hits=1, max_age=3, duplicate_iou=0.9)
    )
    assert all(len(items) == 2 for items in tracks.values())
    metrics = evaluate_tracking(tracks, truth)
    assert metrics["fp"] == 0 and metrics["fn"] == 0
    assert metrics["idsw"] == 0
    assert metrics["mota"] == 1.0

    cam_preds = [
        Detection(f, box(20.0 + 5 * f, 40.0), label="car-1") for f in range(10)
    ]
    cam_truth = {
        f: [Detection(f, box(20.0 + 5 * f, 40.0), label="car-1")] for f in range(10)
    }
    cam_tracks = run_tracking_sequence(
        cam_preds, config=TrackerConfig(min_hits=1, velocity_weight=0.8)
    )
    assert evaluate_tracking(cam_tracks, cam_truth)["idsw"] == 0


def test_crossing_documents_iou_association_limitation():
    preds: list[Detection] = []
    truth: dict[int, list[Detection]] = {}
    for frame in range(16):
        first = box(10.0 + 6 * frame, 20.0, 18.0, 10.0)
        second = box(120.0 - 3 * frame, 20.0, 18.0, 10.0)
        truth[frame] = [
            Detection(frame, first, label="a"),
            Detection(frame, second, label="b"),
        ]
        preds.extend(truth[frame])
    tracks = run_tracking_sequence(
        preds, config=TrackerConfig(min_hits=1, max_age=3)
    )
    metrics = evaluate_tracking(tracks, truth)
    assert metrics["mota"] >= 0.9  # boxes all detected; IDSW penalty applies
    assert metrics["idsw"] >= 1  # IoU-only association swaps at the crossing
    assert metrics["idf1"] < 1.0


def test_metrics_penalize_identity_switches():
    frames = 6
    # Ground-truth identities alternate sides while detector boxes stay put.
    truth = {
        f: [
            Detection(f, box(10.0, 20.0), label="a" if f % 2 == 0 else "b"),
            Detection(f, box(60.0, 20.0), label="b" if f % 2 == 0 else "a"),
        ]
        for f in range(frames)
    }
    preds = [
        item for items in truth.values() for item in items
    ]
    tracks = run_tracking_sequence(
        preds, config=TrackerConfig(min_hits=1, max_age=2)
    )
    metrics = evaluate_tracking(tracks, truth)
    assert metrics["mota"] < 0.5  # IDSW penalty
    assert metrics["idf1"] < 0.6
    assert metrics["idsw"] >= 4
    assert metrics["hota"] < 0.9


def test_visualization_and_validation():
    image = __import__("numpy").zeros((80, 160, 3), dtype="uint8")
    preds, _ = straight_sequence(frames=3)
    tracks = run_tracking_sequence(preds, config=TrackerConfig(min_hits=1))
    overlay = visualize_tracks(image, tracks[2])
    assert overlay.shape == image.shape
    assert not __import__("numpy").array_equal(overlay, image)
    with pytest.raises(ValueError, match="bbox"):
        Detection(0, (10.0, 10.0, 5.0, 20.0))
    with pytest.raises(ValueError, match="max_age"):
        TrackerConfig(max_age=-1)
    with pytest.raises(ValueError, match="iou_threshold"):
        TrackerConfig(iou_threshold=1.5)
