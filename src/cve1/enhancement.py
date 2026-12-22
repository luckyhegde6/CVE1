"""Color-preserving luminance enhancement workflows."""

from typing import Literal

import cv2
import numpy as np

from cve1.image_io import ImageArray
from cve1.processing import apply_clahe, equalize_histogram

EnhancementMethod = Literal["global", "clahe"]


def enhance_luminance(
    image: ImageArray,
    *,
    method: EnhancementMethod = "clahe",
    clip_limit: float = 2.0,
    tile_grid_size: tuple[int, int] = (8, 8),
) -> ImageArray:
    """Enhance grayscale intensity or BGR luminance.\n\n    Color channels are not equalized independently.\n    """
    if image.dtype != np.uint8:
        raise ValueError("image must use uint8 pixel values.")
    if image.ndim == 2:
        luminance = image
        color_space = None
    elif image.ndim == 3 and image.shape[2] == 3:
        color_space = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        luminance = color_space[:, :, 0]
    else:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")

    if method == "global":
        enhanced = equalize_histogram(luminance)
    elif method == "clahe":
        enhanced = apply_clahe(
            luminance, clip_limit=clip_limit, tile_grid_size=tile_grid_size
        )
    else:
        raise ValueError("method must be 'global' or 'clahe'.")

    if color_space is None:
        return enhanced

    color_space[:, :, 0] = enhanced
    return cv2.cvtColor(color_space, cv2.COLOR_LAB2BGR)
