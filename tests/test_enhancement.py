"""Tests for the color-preserving enhancement project."""

import cv2
import numpy as np
import pytest

from scripts.enhance_image import build_parser

from cve1.enhancement import enhance_luminance


@pytest.fixture
def low_light_bgr() -> np.ndarray:
    image = np.full((48, 64, 3), (24, 32, 40), dtype=np.uint8)
    image[12:36, 16:48] = (55, 72, 90)
    return image


@pytest.mark.parametrize("method", ["global", "clahe"])
def test_color_enhancement_preserves_shape_and_dtype(
    low_light_bgr: np.ndarray, method: str
) -> None:
    result = enhance_luminance(low_light_bgr, method=method)
    assert result.shape == low_light_bgr.shape
    assert result.dtype == np.uint8
    assert int(result.min()) >= 0
    assert int(result.max()) <= 255


def test_color_enhancement_preserves_lab_chroma(low_light_bgr: np.ndarray) -> None:
    result = enhance_luminance(low_light_bgr, method="clahe")
    original_lab = cv2.cvtColor(low_light_bgr, cv2.COLOR_BGR2LAB)
    result_lab = cv2.cvtColor(result, cv2.COLOR_BGR2LAB)
    assert np.abs(
        original_lab[:, :, 1:].astype(np.int16)
        - result_lab[:, :, 1:].astype(np.int16)
    ).mean() <= 5.0


@pytest.mark.parametrize("method", ["global", "clahe"])
def test_grayscale_enhancement_remains_grayscale(method: str) -> None:
    image = np.tile(np.arange(64, dtype=np.uint8), (48, 1))
    result = enhance_luminance(image, method=method)
    assert result.shape == image.shape
    assert result.ndim == 2


def test_unknown_method_is_rejected(low_light_bgr: np.ndarray) -> None:
    with pytest.raises(ValueError, match="method"):
        enhance_luminance(low_light_bgr, method="unknown")  # type: ignore[arg-type]


def test_invalid_image_shape_is_rejected() -> None:
    with pytest.raises(ValueError, match="grayscale or 3-channel"):
        enhance_luminance(np.zeros((8, 8, 4), dtype=np.uint8))


def test_non_uint8_image_is_rejected() -> None:
    with pytest.raises(ValueError, match="uint8"):
        enhance_luminance(np.zeros((8, 8), dtype=np.float32))


def test_clahe_parameters_are_validated(low_light_bgr: np.ndarray) -> None:
    with pytest.raises(ValueError, match="clip_limit"):
        enhance_luminance(low_light_bgr, clip_limit=0)
    with pytest.raises(ValueError, match="tile_grid_size"):
        enhance_luminance(low_light_bgr, tile_grid_size=(0, 8))


def test_cli_parser_accepts_clahe_configuration() -> None:
    args = build_parser().parse_args(
        [
            "--input", "input.png",
            "--output", "output.png",
            "--method", "clahe",
            "--clip-limit", "3.0",
            "--tile-grid", "4", "6",
        ]
    )
    assert args.method == "clahe"
    assert args.clip_limit == 3.0
    assert args.tile_grid == [4, 6]


def test_cli_parser_defaults_to_clahe() -> None:
    args = build_parser().parse_args(["--input", "in.png", "--output", "out.png"])
    assert args.method == "clahe"
    assert args.clip_limit == 2.0
    assert args.tile_grid == (8, 8)
