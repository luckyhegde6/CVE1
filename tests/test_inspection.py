"""Offline tests for part counting, shape classification, and evaluation."""

import cv2
import numpy as np
import pytest

from cve1.inspection import (
    InspectionConfig,
    classify_shape,
    evaluate_inspection,
    inspect_parts,
)


def make_scene(
    *, noise: bool = False
) -> tuple[np.ndarray, list[tuple[int, int, int, int]]]:
    canvas = np.zeros((220, 320, 3), dtype=np.uint8)
    cv2.circle(canvas, (60, 60), 22, (230, 230, 230), -1)
    cv2.rectangle(canvas, (130, 38), (172, 80), (230, 230, 230), -1)
    cv2.rectangle(canvas, (210, 40), (280, 76), (230, 230, 230), -1)
    # Washer: outer disc with a large central hole; still one part.
    cv2.circle(canvas, (70, 160), 25, (230, 230, 230), -1)
    cv2.circle(canvas, (70, 160), 10, (0, 0, 0), -1)
    boxes = [
        (38, 38, 44, 44),
        (130, 38, 42, 42),
        (210, 40, 70, 36),
        (45, 135, 50, 50),
    ]
    if noise:
        rng = np.random.default_rng(7)
        for _ in range(25):
            x, y = int(rng.integers(5, 315)), int(rng.integers(5, 215))
            canvas[y : y + 2, x : x + 2] = (240, 240, 240)
    return canvas, boxes


def test_counts_shapes_ignores_holes_and_speckle_without_mutating_input():
    scene, boxes = make_scene(noise=True)
    original = scene.copy()
    result = inspect_parts(scene, config=InspectionConfig(min_area=100))
    assert np.array_equal(scene, original)
    assert result.count == 4
    assert [part.shape for part in result.components] == [
        "circle",
        "square",
        "rectangle",
        "circle",
    ]
    assert all(not part.touches_border for part in result.components)
    assert result.annotated.shape == scene.shape
    assert result.runtime_ms >= 0.0
    metrics = evaluate_inspection(result, expected_count=4, expected_boxes=boxes)
    assert metrics["count_accuracy"] == 1.0
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 1.0


def test_touching_parts_report_as_one_merged_component():
    scene = np.zeros((120, 200, 3), dtype=np.uint8)
    cv2.circle(scene, (70, 60), 25, (230, 230, 230), -1)
    cv2.circle(scene, (105, 60), 25, (230, 230, 230), -1)
    result = inspect_parts(scene, config=InspectionConfig(min_area=100))
    assert result.count == 1
    assert result.components[0].area > 1500


def test_border_touching_part_is_flagged_and_can_be_excluded():
    scene = np.zeros((120, 160, 3), dtype=np.uint8)
    cv2.rectangle(scene, (0, 30), (35, 80), (230, 230, 230), -1)
    cv2.circle(scene, (100, 60), 20, (230, 230, 230), -1)
    included = inspect_parts(scene, config=InspectionConfig(min_area=100))
    assert included.count == 2
    assert [part.touches_border for part in included.components] == [True, False]
    excluded = inspect_parts(
        scene, config=InspectionConfig(min_area=100, exclude_border=True)
    )
    assert excluded.count == 1
    assert excluded.components[0].touches_border is False


def test_empty_mask_and_invalid_configuration():
    scene = np.full((80, 80, 3), 10, dtype=np.uint8)
    result = inspect_parts(scene)
    assert result.count == 0
    assert result.components == ()
    expected_gray = cv2.cvtColor(scene[:, :, 0], cv2.COLOR_GRAY2BGR)
    assert np.array_equal(result.annotated, expected_gray)
    with pytest.raises(ValueError, match="threshold"):
        InspectionConfig(threshold=256)
    with pytest.raises(ValueError, match="morph_kernel"):
        InspectionConfig(morph_kernel=4)
    with pytest.raises(ValueError, match="max_area"):
        InspectionConfig(min_area=100, max_area=50)
    with pytest.raises(ValueError, match="uint8"):
        inspect_parts(np.zeros((10, 10), dtype=np.float32))


def test_evaluate_reports_missed_and_extra_parts():
    scene, boxes = make_scene()
    result = inspect_parts(scene, config=InspectionConfig(min_area=100))
    extra_box = (0, 0, 10, 10)
    metrics = evaluate_inspection(
        result, expected_count=5, expected_boxes=boxes + [extra_box]
    )
    assert metrics["count_accuracy"] == pytest.approx(0.8)
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == pytest.approx(0.8)
    assert metrics["false_negatives"] == 1
    assert classify_shape(0.94, 0.99, 1.0, 0.81) == "circle"
    assert classify_shape(0.84, 0.99, 1.0, 0.99) == "square"
    assert classify_shape(0.74, 0.99, 2.0, 0.95) == "rectangle"
    assert classify_shape(0.30, 0.50, 1.0, 0.50) == "unknown"
