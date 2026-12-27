"""Deterministic detection-to-track association and MOT evaluation."""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace

import cv2
import numpy as np

from cve1.image_io import ImageArray

Box = tuple[float, float, float, float]  # x1, y1, x2, y2
EVAL_IOU = 0.5


@dataclass(frozen=True)
class TrackerConfig:
    """Association thresholds and identity lifecycle settings."""

    max_age: int = 5
    min_hits: int = 2
    iou_threshold: float = 0.3
    velocity_weight: float = 0.0
    max_center_distance: float | None = None
    duplicate_iou: float = 0.9

    def __post_init__(self) -> None:
        if (
            isinstance(self.max_age, bool)
            or not isinstance(self.max_age, int)
            or self.max_age < 0
        ):
            raise ValueError("max_age must be a non-negative integer.")
        if (
            isinstance(self.min_hits, bool)
            or not isinstance(self.min_hits, int)
            or self.min_hits < 1
        ):
            raise ValueError("min_hits must be at least one.")
        if not 0.0 <= self.iou_threshold <= 1.0:
            raise ValueError("iou_threshold must be between 0 and 1.")
        if not 0.0 <= self.velocity_weight <= 1.0:
            raise ValueError("velocity_weight must be between 0 and 1.")
        if self.max_center_distance is not None and self.max_center_distance <= 0:
            raise ValueError("max_center_distance must be positive.")
        if not 0.0 <= self.duplicate_iou <= 1.0:
            raise ValueError("duplicate_iou must be between 0 and 1.")


@dataclass(frozen=True)
class Detection:
    """One detector output for a specific frame."""

    frame: int
    bbox: Box
    confidence: float = 1.0
    label: str = "object"

    def __post_init__(self) -> None:
        _validate_box(self.bbox)
        if (
            isinstance(self.frame, bool)
            or not isinstance(self.frame, int)
            or self.frame < 0
        ):
            raise ValueError("frame must be a non-negative integer.")
        if not math.isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1.")


@dataclass(frozen=True)
class Track:
    """One identity with its latest box, lifecycle state, and centre history."""

    track_id: int
    state: str  # "active", "lost", "finished"
    bbox: Box
    age: int
    hits: int
    misses: int
    label: str
    history: tuple[tuple[float, float], ...] = field(default_factory=tuple)

    @property
    def confirmed(self) -> bool:
        return self.state == "active" and self.hits >= 1


def _validate_box(box: Box) -> None:
    if len(box) != 4 or not all(math.isfinite(value) for value in box):
        raise ValueError("bbox must be a finite (x1, y1, x2, y2) tuple.")
    x1, y1, x2, y2 = box
    if x2 <= x1 or y2 <= y1:
        raise ValueError("bbox must have x2 > x1 and y2 > y1.")


def box_iou(first: Box, second: Box) -> float:
    """Return intersection-over-union of two axis-aligned boxes."""
    x1 = max(first[0], second[0])
    y1 = max(first[1], second[1])
    x2 = min(first[2], second[2])
    y2 = min(first[3], second[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area1 = (first[2] - first[0]) * (first[3] - first[1])
    area2 = (second[2] - second[0]) * (second[3] - second[1])
    union = area1 + area2 - intersection
    return intersection / union if union > 0 else 0.0


def box_center(box: Box) -> tuple[float, float]:
    return ((box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0)


def center_distance(first: Box, second: Box) -> float:
    ax, ay = box_center(first)
    bx, by = box_center(second)
    return math.hypot(ax - bx, ay - by)


def _shift_box(box: Box, dx: float, dy: float) -> Box:
    return (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)


def _suppress_duplicates(
    detections: Sequence[Detection], threshold: float
) -> list[Detection]:
    ordered = sorted(detections, key=lambda item: (-item.confidence, item.bbox))
    kept: list[Detection] = []
    for candidate in ordered:
        if any(box_iou(candidate.bbox, chosen.bbox) >= threshold for chosen in kept):
            continue
        kept.append(candidate)
    return kept


class Tracker:
    """Incremental multi-object tracker with explicit lost-track recovery."""

    def __init__(self, config: TrackerConfig | None = None) -> None:
        self.config = config or TrackerConfig()
        self._tracks: list[Track] = []
        self._next_id = 1
        self._velocities: dict[int, tuple[float, float]] = {}

    def update(self, detections: Iterable[Detection]) -> list[Track]:
        """Advance one frame and return confirmed active tracks."""
        items = _suppress_duplicates(list(detections), self.config.duplicate_iou)
        frame = min((item.frame for item in items), default=0)
        candidates = [
            track
            for track in self._tracks
            if track.state in {"active", "lost"}
        ]
        predicted = {
            track.track_id: self._predict(track) for track in candidates
        }

        pairs: list[tuple[float, int, int]] = []
        for track in candidates:
            pred = predicted[track.track_id]
            for det_index, det in enumerate(items):
                iou = box_iou(pred, det.bbox)
                if iou < self.config.iou_threshold:
                    continue
                distance = center_distance(pred, det.bbox)
                if (
                    self.config.max_center_distance is not None
                    and distance > self.config.max_center_distance
                ):
                    continue
                cost = 1.0 - iou
                if self.config.max_center_distance:
                    cost += 0.1 * distance / self.config.max_center_distance
                pairs.append((cost, track.track_id, det_index))
        pairs.sort(key=lambda item: (item[0], item[1], item[2]))

        used_tracks: set[int] = set()
        used_dets: set[int] = set()
        for _, track_id, det_index in pairs:
            if track_id in used_tracks or det_index in used_dets:
                continue
            used_tracks.add(track_id)
            used_dets.add(det_index)
            self._assign(track_id, items[det_index], frame)

        for track in candidates:
            if track.track_id in used_tracks:
                continue
            misses = track.misses + 1
            state = "active" if misses == 0 else "lost"
            finished = misses > self.config.max_age
            updated = replace(
                track,
                state="finished" if finished else state,
                misses=misses,
                age=track.age + 1,
            )
            self._replace_track(updated)
            if finished:
                self._velocities.pop(track.track_id, None)

        for index, det in enumerate(items):
            if index in used_dets:
                continue
            new_track = Track(
                track_id=self._next_id,
                state="active",
                bbox=det.bbox,
                age=1,
                hits=1,
                misses=0,
                label=det.label,
                history=(box_center(det.bbox),),
            )
            self._next_id += 1
            self._tracks.append(new_track)

        return [track for track in self._tracks if track.confirmed]

    def _predict(self, track: Track) -> Box:
        velocity = self._velocities.get(track.track_id)
        if velocity is None or self.config.velocity_weight == 0:
            return track.bbox
        steps = max(1, track.misses)
        return _shift_box(
            track.bbox,
            steps * self.config.velocity_weight * velocity[0],
            steps * self.config.velocity_weight * velocity[1],
        )

    def _assign(self, track_id: int, det: Detection, frame: int) -> None:
        for index, track in enumerate(self._tracks):
            if track.track_id != track_id:
                continue
            previous = box_center(track.bbox)
            current = box_center(det.bbox)
            velocity = (current[0] - previous[0], current[1] - previous[1])
            if len(track.history) >= 2:
                self._velocities[track_id] = velocity
            updated = replace(
                track,
                state="active",
                bbox=det.bbox,
                age=track.age + 1,
                hits=track.hits + 1,
                misses=0,
                history=track.history + (current,),
            )
            self._tracks[index] = updated
            return

    def _replace_track(self, updated: Track) -> None:
        for index, track in enumerate(self._tracks):
            if track.track_id == updated.track_id:
                self._tracks[index] = updated
                return


def run_tracking_sequence(
    detections: Iterable[Detection], *, config: TrackerConfig | None = None
) -> dict[int, list[Track]]:
    """Run tracking over a sorted sequence and return confirmed tracks per frame."""
    by_frame: dict[int, list[Detection]] = {}
    for det in detections:
        by_frame.setdefault(det.frame, []).append(det)
    tracker = Tracker(config)
    result: dict[int, list[Track]] = {}
    if not by_frame:
        return result
    for frame in range(max(by_frame) + 1):
        # Call update even on frames without detections so misses/lifecycle advance.
        result[frame] = tracker.update(by_frame.get(frame, ()))
    return result


def evaluate_tracking(
    tracks_by_frame: dict[int, Sequence[Track]],
    ground_truth_by_frame: dict[int, Sequence[Detection]],
    *,
    iou_threshold: float = EVAL_IOU,
) -> dict[str, float | int]:
    """Compute MOTA, IDF1, HOTA (alpha=0.5), ID switches, and counts."""
    total_gt = sum(len(items) for items in ground_truth_by_frame.values())
    confirmed_frames = {
        frame: [track for track in tracks if track.confirmed]
        for frame, tracks in tracks_by_frame.items()
    }
    total_tracks = sum(len(items) for items in confirmed_frames.values())
    tp = fp = fn = idsw = 0
    gt_counts: dict[str, int] = {}
    track_counts: dict[int, int] = {}
    match_counts: dict[tuple[str, int], int] = {}
    gt_last_track: dict[str, int] = {}

    for frame in sorted(ground_truth_by_frame):
        gt_items = ground_truth_by_frame[frame]
        tr_items = confirmed_frames.get(frame, [])
        pairs = [
            (box_iou(gt.bbox, track.bbox), gt_index, tr_index)
            for gt_index, gt in enumerate(gt_items)
            for tr_index, track in enumerate(tr_items)
            if box_iou(gt.bbox, track.bbox) >= iou_threshold
        ]
        pairs.sort(key=lambda item: (-item[0], item[1], item[2]))
        used_gt: set[int] = set()
        used_tr: set[int] = set()
        for _, gt_index, tr_index in pairs:
            if gt_index in used_gt or tr_index in used_tr:
                continue
            used_gt.add(gt_index)
            used_tr.add(tr_index)
            tp += 1
            gt_id = gt_items[gt_index].label
            track_id = tr_items[tr_index].track_id
            gt_counts[gt_id] = gt_counts.get(gt_id, 0) + 1
            track_counts[track_id] = track_counts.get(track_id, 0) + 1
            match_counts[(gt_id, track_id)] = (
                match_counts.get((gt_id, track_id), 0) + 1
            )
            if gt_id in gt_last_track and gt_last_track[gt_id] != track_id:
                idsw += 1
            gt_last_track[gt_id] = track_id
        fp += len(tr_items) - len(used_tr)
        fn += len(gt_items) - len(used_gt)

    # Greedy one-to-one identity mapping between GT IDs and track IDs.
    used_gt_ids: set[str] = set()
    used_track_ids: set[int] = set()
    idtp = 0
    for (gt_id, track_id), count in sorted(
        match_counts.items(), key=lambda item: (-item[1], item[0][0], item[0][1])
    ):
        if gt_id in used_gt_ids or track_id in used_track_ids:
            continue
        used_gt_ids.add(gt_id)
        used_track_ids.add(track_id)
        idtp += count
    idfp = max(0, total_tracks - idtp)
    idfn = max(0, total_gt - idtp)
    idf1 = 2 * idtp / (2 * idtp + idfp + idfn) if 2 * idtp + idfp + idfn else 0.0
    mota = max(0.0, 1.0 - (fp + fn + idsw) / total_gt) if total_gt else 0.0
    deta = tp / (tp + fp + fn) if tp + fp + fn else 0.0
    assa = (
        sum(
            sum(
                count / (gt_counts[gt_id] + track_counts[track_id] - count)
                for (candidate_gt, track_id), count in match_counts.items()
                if candidate_gt == gt_id
            )
            for gt_id in gt_counts
        )
        / len(gt_counts)
        if gt_counts
        else 0.0
    )
    hota = math.sqrt(deta * assa)
    return {
        "mota": round(mota, 4),
        "idf1": round(idf1, 4),
        "hota": round(hota, 4),
        "deta": round(deta, 4),
        "assa": round(assa, 4),
        "idsw": idsw,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "gt_objects": total_gt,
    }


def visualize_tracks(
    frame: ImageArray, tracks: Sequence[Track], *, max_history: int = 30
) -> np.ndarray:
    """Draw boxes, IDs, and recent trajectories on a frame copy."""
    if frame.dtype != np.uint8 or frame.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    canvas = (
        cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR) if frame.ndim == 2 else frame.copy()
    )
    palette = ((0, 220, 0), (255, 160, 0), (0, 180, 255), (220, 80, 220))
    for track in tracks:
        color = palette[(track.track_id - 1) % len(palette)]
        x1, y1, x2, y2 = (int(round(value)) for value in track.bbox)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 1)
        cv2.putText(
            canvas,
            f"ID {track.track_id}",
            (x1, max(11, y1 - 3)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.35,
            color,
            1,
            cv2.LINE_AA,
        )
        points = [
            (int(round(px)), int(round(py)))
            for px, py in track.history[-max_history:]
        ]
        if len(points) >= 2:
            cv2.polylines(canvas, [np.array(points, np.int32)], False, color, 1)
    return canvas
