"""Tests for the pure helpers behind the desktop playground."""

import numpy as np
import pytest

from cve1.playground import (
    OPERATION_NAMES,
    apply_operation,
    fit_dimensions,
    to_pil_image,
)


@pytest.fixture
def color_image() -> np.ndarray:
    image = np.zeros((16, 16, 3), dtype=np.uint8)
    image[4:12, 4:12] = (255, 255, 255)
    return image


def test_registry_exposes_expected_operations() -> None:
    assert {
        "grayscale",
        "gaussian blur",
        "canny edges",
        "binary threshold",
        "equalize histogram",
        "clahe",
    } == set(OPERATION_NAMES)


def test_apply_operation_rejects_unknown_name(color_image: np.ndarray) -> None:
    with pytest.raises(ValueError, match="Unknown operation"):
        apply_operation(color_image, "sharpen")


def test_apply_grayscale_returns_two_dimensions(color_image: np.ndarray) -> None:
    result = apply_operation(color_image, "grayscale")
    assert result.shape == (16, 16)
    assert result.dtype == np.uint8


def test_apply_operation_uses_default_parameters(color_image: np.ndarray) -> None:
    result = apply_operation(color_image, "binary threshold")
    assert set(np.unique(result)).issubset({0, 255})


def test_apply_operation_uses_supplied_parameters(color_image: np.ndarray) -> None:
    dark = apply_operation(color_image, "binary threshold", {"threshold": 255})
    assert np.all(dark == 0)


def test_apply_operation_coerces_integer_parameters(color_image: np.ndarray) -> None:
    result = apply_operation(color_image, "gaussian blur", {"kernel_size": 3.0})
    assert result.shape == color_image.shape


def test_apply_operation_propagates_validation_errors(color_image: np.ndarray) -> None:
    with pytest.raises(ValueError, match="positive odd"):
        apply_operation(color_image, "gaussian blur", {"kernel_size": 4})
    with pytest.raises(ValueError, match="between"):
        apply_operation(color_image, "binary threshold", {"threshold": 300})


def test_to_pil_image_converts_bgr_to_rgb() -> None:
    image = np.zeros((2, 2, 3), dtype=np.uint8)
    image[0, 0] = (0, 0, 255)  # BGR blue
    picture = to_pil_image(image)
    assert picture.mode == "RGB"
    assert picture.getpixel((0, 0)) == (255, 0, 0)


def test_to_pil_image_accepts_grayscale() -> None:
    image = np.zeros((4, 4), dtype=np.uint8)
    picture = to_pil_image(image)
    assert picture.mode == "RGB"
    assert picture.getpixel((0, 0)) == (0, 0, 0)


def test_to_pil_image_rejects_unsupported_shape() -> None:
    with pytest.raises(ValueError, match="Unsupported image shape"):
        to_pil_image(np.zeros((4, 4, 4), dtype=np.uint8))


def test_fit_dimensions_preserves_aspect_ratio() -> None:
    assert fit_dimensions(400, 200, 100, 100) == (100, 50)
    assert fit_dimensions(200, 400, 100, 100) == (50, 100)


def test_fit_dimensions_does_not_upscale() -> None:
    assert fit_dimensions(20, 10, 100, 100) == (20, 10)


def test_fit_dimensions_rejects_non_positive() -> None:
    with pytest.raises(ValueError, match="positive"):
        fit_dimensions(0, 10, 100, 100)
