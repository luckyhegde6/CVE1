"""Small, explicit OpenCV image-processing operations."""

from typing import cast

import cv2
import numpy as np
from numpy.typing import NDArray

from cve1.image_io import ImageArray


def to_grayscale(image: ImageArray) -> ImageArray:
    """Convert BGR to grayscale; copy grayscale input."""
    if image.ndim == 2:
        return image.copy()
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")
    return cast(ImageArray, cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))


def gaussian_blur(image: ImageArray, kernel_size: int = 5) -> ImageArray:
    """Apply Gaussian smoothing with a positive odd kernel size."""
    if kernel_size <= 0 or kernel_size % 2 == 0:
        raise ValueError("kernel_size must be a positive odd integer.")
    return cast(
        ImageArray, cv2.GaussianBlur(image, (kernel_size, kernel_size), sigmaX=0)
    )


def canny_edges(
    image: ImageArray, threshold1: float = 100, threshold2: float = 200
) -> ImageArray:
    """Compute Canny edges from a grayscale image."""
    if threshold1 < 0 or threshold2 < 0 or threshold1 >= threshold2:
        raise ValueError("Require 0 <= threshold1 < threshold2.")
    return cast(ImageArray, cv2.Canny(to_grayscale(image), threshold1, threshold2))


def binary_threshold(image: ImageArray, threshold: float = 127) -> ImageArray:
    """Apply a binary threshold to a grayscale image."""
    if not 0 <= threshold <= 255:
        raise ValueError("threshold must be between 0 and 255.")
    _, result = cv2.threshold(
        to_grayscale(image), threshold, 255, cv2.THRESH_BINARY
    )
    return cast(ImageArray, result)


def equalize_histogram(image: ImageArray) -> ImageArray:
    """Apply global histogram equalization to grayscale intensity."""
    return cast(ImageArray, cv2.equalizeHist(to_grayscale(image)))


def apply_clahe(
    image: ImageArray,
    *,
    clip_limit: float = 2.0,
    tile_grid_size: tuple[int, int] = (8, 8),
) -> ImageArray:
    """Apply CLAHE to grayscale intensity values."""
    if clip_limit <= 0:
        raise ValueError("clip_limit must be positive.")
    if len(tile_grid_size) != 2 or any(
        not isinstance(value, int) or value <= 0 for value in tile_grid_size
    ):
        raise ValueError("tile_grid_size must contain two positive integers.")
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
    try:
        return cast(ImageArray, clahe.apply(to_grayscale(image)))
    finally:
        clahe.collectGarbage()


def find_contours(
    image: ImageArray,
    *,
    mode: int = cv2.RETR_EXTERNAL,
    method: int = cv2.CHAIN_APPROX_SIMPLE,
) -> tuple[list[NDArray[np.int32]], NDArray[np.int32] | None]:
    """Find contours from nonzero foreground pixels in a binary-like image."""
    gray = to_grayscale(image)
    binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY)[1]
    contours, hierarchy = cv2.findContours(binary, mode, method)
    return (
        [cast(NDArray[np.int32], contour) for contour in contours],
        cast(NDArray[np.int32] | None, hierarchy),
    )


def connected_components(
    image: ImageArray, *, connectivity: int = 8
) -> tuple[int, NDArray[np.int32], NDArray[np.int32], NDArray[np.float64]]:
    """Label foreground components and return count, labels, stats and centroids."""
    if connectivity not in (4, 8):
        raise ValueError("connectivity must be either 4 or 8.")
    gray = to_grayscale(image)
    binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY)[1]
    count, labels, stats, centroids = cv2.connectedComponentsWithStats(
        binary, connectivity=connectivity
    )
    return (
        int(count),
        cast(NDArray[np.int32], labels),
        cast(NDArray[np.int32], stats),
        cast(NDArray[np.float64], centroids),
    )
