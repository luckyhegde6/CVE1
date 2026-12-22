"""Tests for initial image-processing operations."""

import numpy as np
import pytest

from cve1.processing import binary_threshold, canny_edges, gaussian_blur, to_grayscale


@pytest.fixture
def color_image() -> np.ndarray:
    image = np.zeros((32, 32, 3), dtype=np.uint8)
    image[8:24, 8:24] = (255, 255, 255)
    return image


def test_to_grayscale_returns_single_channel(color_image: np.ndarray) -> None:
    result = to_grayscale(color_image)
    assert result.shape == (32, 32)
    assert result.dtype == np.uint8


def test_to_grayscale_copies_grayscale() -> None:
    image = np.zeros((8, 8), dtype=np.uint8)
    result = to_grayscale(image)
    assert result.shape == image.shape
    assert result is not image


def test_gaussian_blur_preserves_dimensions(color_image: np.ndarray) -> None:
    assert gaussian_blur(color_image, 3).shape == color_image.shape


@pytest.mark.parametrize("kernel", [0, -1, 2, 4])
def test_gaussian_blur_rejects_invalid_kernel(
    color_image: np.ndarray, kernel: int
) -> None:
    with pytest.raises(ValueError, match="positive odd"):
        gaussian_blur(color_image, kernel)


def test_canny_edges_returns_binary_grayscale(color_image: np.ndarray) -> None:
    result = canny_edges(color_image)
    assert result.shape == (32, 32)
    assert set(np.unique(result)).issubset({0, 255})


def test_canny_rejects_invalid_threshold_order(color_image: np.ndarray) -> None:
    with pytest.raises(ValueError, match="threshold1"):
        canny_edges(color_image, 200, 100)


def test_binary_threshold_returns_binary_image(color_image: np.ndarray) -> None:
    result = binary_threshold(color_image, 127)
    assert result.shape == (32, 32)
    assert set(np.unique(result)).issubset({0, 255})


def test_binary_threshold_rejects_out_of_range(color_image: np.ndarray) -> None:
    with pytest.raises(ValueError, match="between 0 and 255"):
        binary_threshold(color_image, 300)
