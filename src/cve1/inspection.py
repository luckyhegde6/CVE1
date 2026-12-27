"""Deterministic industrial part counting and shape inspection."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import cv2
import numpy as np

from cve1.image_io import ImageArray
from cve1.processing import to_grayscale

IOU_THRESHOLD = 0.5


@dataclass(frozen=True)
class InspectionConfig:
    """Threshold, morphology, and acceptance settings for part inspection."""

    threshold: int = 127
    min_area: int = 40
    max_area: int | None = None
    morph_kernel: int = 3
    open_iterations: int = 1
    close_iterations: int = 1
    min_circularity: float = 0.0
    min_solidity: float = 0.0
    exclude_border: bool = False

    def __post_init__(self) -> None:
        if not 0 <= self.threshold <= 255:
            raise ValueError("threshold must be between 0 and 255.")
        if self.min_area < 1:
            raise ValueError("min_area must be positive.")
        if self.max_area is not None and self.max_area < self.min_area:
            raise ValueError("max_area must be at least min_area.")
        if (
            isinstance(self.morph_kernel, bool)
            or not isinstance(self.morph_kernel, int)
            or self.morph_kernel < 1
            or self.morph_kernel > 31
            or self.morph_kernel % 2 == 0
        ):
            raise ValueError("morph_kernel must be an odd integer from 1 to 31.")
        for name in ("open_iterations", "close_iterations"):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not 0 <= value <= 5
            ):
                raise ValueError(f"{name} must be an integer from 0 to 5.")
        if not 0.0 <= self.min_circularity <= 1.0:
            raise ValueError("min_circularity must be between 0 and 1.")
        if not 0.0 <= self.min_solidity <= 1.0:
            raise ValueError("min_solidity must be between 0 and 1.")


@dataclass(frozen=True)
class PartRegion:
    """Geometry of one accepted connected foreground component."""

    label: int
    bbox: tuple[int, int, int, int]  # x, y, width, height
    area: int
    perimeter: float
    circularity: float
    solidity: float
    extent: float
    aspect_ratio: float
    centroid: tuple[float, float]
    touches_border: bool
    shape: str


@dataclass(frozen=True)
class InspectionResult:
    """Filled binary mask, accepted parts, annotated copy, and runtime."""

    mask: np.ndarray
    components: tuple[PartRegion, ...]
    count: int
    annotated: np.ndarray
    config: InspectionConfig
    runtime_ms: float


def classify_shape(
    circularity: float, solidity: float, aspect_ratio: float, extent: float
) -> str:
    """Classify a compact part using circularity, convexity, and bbox fill."""
    if solidity < 0.85:
        return "unknown"
    if circularity >= 0.88 and extent < 0.90 and 0.80 <= aspect_ratio <= 1.25:
        return "circle"
    if extent >= 0.85 and 0.75 <= aspect_ratio <= 1.25:
        return "square"
    if extent >= 0.70:
        return "rectangle"
    return "unknown"


def inspect_parts(
    image: ImageArray, *, config: InspectionConfig | None = None
) -> InspectionResult:
    """Count and measure high-contrast parts without modifying the input."""
    started = time.perf_counter()
    settings = config or InspectionConfig()
    _validate_image(image)
    gray = to_grayscale(image) if image.ndim == 3 else image.copy()
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    binary = np.where(blurred > settings.threshold, 255, 0).astype(np.uint8)

    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (settings.morph_kernel, settings.morph_kernel)
    )
    if settings.open_iterations:
        binary = cv2.morphologyEx(
            binary, cv2.MORPH_OPEN, kernel, iterations=settings.open_iterations
        )
    if settings.close_iterations:
        binary = cv2.morphologyEx(
            binary, cv2.MORPH_CLOSE, kernel, iterations=settings.close_iterations
        )

    external_contours = _find_contours(binary)
    filled = np.zeros_like(binary)
    cv2.drawContours(filled, external_contours, -1, 255, thickness=-1)
    height, width = filled.shape
    _, labels, stats, centroids = cv2.connectedComponentsWithStats(
        filled, connectivity=8
    )

    components: list[PartRegion] = []
    for label in range(1, len(stats)):
        x, y, box_w, box_h, area = (int(value) for value in stats[label])
        if area < settings.min_area or (
            settings.max_area is not None and area > settings.max_area
        ):
            continue
        touches_border = x == 0 or y == 0 or x + box_w == width or y + box_h == height
        if settings.exclude_border and touches_border:
            continue
        component_mask = np.where(labels == label, 255, 0).astype(np.uint8)
        contours = _find_contours(component_mask)
        if not contours:
            continue
        contour = max(contours, key=cv2.contourArea)
        perimeter = float(cv2.arcLength(contour, True))
        circularity = (
            4.0 * math.pi * area / (perimeter * perimeter) if perimeter > 0 else 0.0
        )
        hull_area = float(cv2.contourArea(cv2.convexHull(contour)))
        solidity = min(1.0, area / hull_area) if hull_area > 0 else 0.0
        aspect_ratio = box_w / box_h if box_h else 0.0
        extent = area / (box_w * box_h) if box_w and box_h else 0.0
        if (
            circularity < settings.min_circularity
            or solidity < settings.min_solidity
        ):
            continue
        components.append(
            PartRegion(
                label=label,
                bbox=(x, y, box_w, box_h),
                area=area,
                perimeter=round(perimeter, 3),
                circularity=round(circularity, 4),
                solidity=round(solidity, 4),
                extent=round(extent, 4),
                aspect_ratio=round(aspect_ratio, 4),
                centroid=(
                    round(float(centroids[label][0]), 2),
                    round(float(centroids[label][1]), 2),
                ),
                touches_border=touches_border,
                shape=classify_shape(circularity, solidity, aspect_ratio, extent),
            )
        )

    annotated = (
        cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image.copy()
    )
    for index, part in enumerate(components, start=1):
        x, y, box_w, box_h = part.bbox
        cv2.rectangle(annotated, (x, y), (x + box_w - 1, y + box_h - 1), (0, 220, 0), 1)
        cv2.circle(
            annotated,
            (round(part.centroid[0]), round(part.centroid[1])),
            2,
            (0, 0, 255),
            -1,
        )
        cv2.putText(
            annotated,
            f"{index}:{part.shape}",
            (x, max(11, y - 3)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.35,
            (0, 220, 0),
            1,
            cv2.LINE_AA,
        )
    return InspectionResult(
        mask=filled,
        components=tuple(components),
        count=len(components),
        annotated=annotated,
        config=settings,
        runtime_ms=round((time.perf_counter() - started) * 1000, 3),
    )


def evaluate_inspection(
    result: InspectionResult,
    *,
    expected_count: int,
    expected_boxes: list[tuple[int, int, int, int]] | None = None,
) -> dict[str, float | int | None]:
    """Compute measured count accuracy and optional IoU-based instance P/R."""
    if expected_count < 0:
        raise ValueError("expected_count must be non-negative.")
    accuracy = max(
        0.0, 1.0 - abs(result.count - expected_count) / max(1, expected_count)
    )
    metrics: dict[str, float | int | None] = {
        "count": result.count,
        "expected_count": expected_count,
        "count_accuracy": round(accuracy, 4),
        "runtime_ms": result.runtime_ms,
        "precision": None,
        "recall": None,
        "f1": None,
        "true_positives": None,
        "false_positives": None,
        "false_negatives": None,
    }
    if expected_boxes is None:
        return metrics
    matched_expected: set[int] = set()
    true_positives = 0
    for part in result.components:
        best_index = None
        best_iou = IOU_THRESHOLD
        for index, box in enumerate(expected_boxes):
            if index in matched_expected:
                continue
            iou = _iou(part.bbox, box)
            if iou >= best_iou:
                best_index, best_iou = index, iou
        if best_index is not None:
            matched_expected.add(best_index)
            true_positives += 1
    false_positives = result.count - true_positives
    false_negatives = len(expected_boxes) - true_positives
    precision = (
        true_positives / (true_positives + false_positives)
        if true_positives + false_positives
        else 0.0
    )
    recall = (
        true_positives / (true_positives + false_negatives)
        if true_positives + false_negatives
        else 0.0
    )
    metrics.update(
        {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(
                2 * precision * recall / (precision + recall)
                if precision + recall
                else 0.0,
                4,
            ),
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
        }
    )
    return metrics


def _validate_image(image: ImageArray) -> None:
    if image.dtype != np.uint8 or image.ndim not in (2, 3):
        raise ValueError("image must be a uint8 grayscale or 3-channel BGR array.")
    if image.ndim == 3 and image.shape[2] != 3:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")


def _find_contours(mask: np.ndarray) -> list[np.ndarray]:
    found = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return list(found[0] if len(found) == 2 else found[1])


def _iou(first: tuple[int, int, int, int], second: tuple[int, int, int, int]) -> float:
    x1, y1, w1, h1 = first
    x2, y2, w2, h2 = second
    ix = max(0, min(x1 + w1, x2 + w2) - max(x1, x2))
    iy = max(0, min(y1 + h1, y2 + h2) - max(y1, y2))
    intersection = ix * iy
    union = w1 * h1 + w2 * h2 - intersection
    return intersection / union if union > 0 else 0.0
