"""Image loading, metadata and saving utilities."""

from pathlib import Path
from typing import cast

import cv2
import numpy as np
from numpy.typing import NDArray

ImageArray = NDArray[np.uint8]


def load_image(path: str | Path, *, grayscale: bool = False) -> ImageArray:
    """Load an image from disk or raise a clear error."""
    image_path = Path(path).expanduser()
    if not image_path.is_file():
        raise FileNotFoundError(f"Input image does not exist: {image_path}")
    mode = cv2.IMREAD_GRAYSCALE if grayscale else cv2.IMREAD_COLOR
    image = cv2.imread(str(image_path), mode)
    if image is None:
        raise ValueError(f"Could not decode image: {image_path}")
    return cast(ImageArray, image)


def save_image(path: str | Path, image: ImageArray) -> Path:
    """Save an image, creating its parent directory when necessary."""
    output_path = Path(path).expanduser()
    if not output_path.suffix:
        raise ValueError("Output path must include an image extension.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(output_path), image):
        raise OSError(f"OpenCV could not write image: {output_path}")
    return output_path


def image_metadata(image: ImageArray) -> dict[str, object]:
    """Return basic image dimensions, channels and dtype."""
    if image.ndim == 2:
        height, width = image.shape
        channels = 1
    elif image.ndim == 3:
        height, width, channels = image.shape
    else:
        raise ValueError(f"Expected a 2D or 3D image, got shape {image.shape}.")
    return {
        "width": int(width),
        "height": int(height),
        "channels": int(channels),
        "dtype": str(image.dtype),
        "shape": tuple(int(value) for value in image.shape),
    }
