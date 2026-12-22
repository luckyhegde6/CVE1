"""Tests for image input/output helpers."""

import numpy as np
import pytest

from cve1.image_io import image_metadata, load_image, save_image


def test_image_metadata_for_color_image() -> None:
    metadata = image_metadata(np.zeros((12, 20, 3), dtype=np.uint8))
    assert metadata["width"] == 20
    assert metadata["height"] == 12
    assert metadata["channels"] == 3


def test_load_image_missing_path_raises(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        load_image(tmp_path / "missing.png")


def test_save_and_load_round_trip(tmp_path) -> None:
    image = np.zeros((10, 10, 3), dtype=np.uint8)
    path = save_image(tmp_path / "nested" / "sample.png", image)
    assert load_image(path).shape == image.shape


def test_save_requires_extension(tmp_path) -> None:
    with pytest.raises(ValueError, match="extension"):
        save_image(tmp_path / "no_extension", np.zeros((2, 2), dtype=np.uint8))
