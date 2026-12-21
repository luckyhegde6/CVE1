"""Small, explicit OpenCV image-processing operations."""

import cv2

from cve1.image_io import ImageArray


def to_grayscale(image: ImageArray) -> ImageArray:
    """Convert BGR to grayscale; copy grayscale input."""
    if image.ndim == 2:
        return image.copy()
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def gaussian_blur(image: ImageArray, kernel_size: int = 5) -> ImageArray:
    """Apply Gaussian smoothing with a positive odd kernel size."""
    if kernel_size <= 0 or kernel_size % 2 == 0:
        raise ValueError("kernel_size must be a positive odd integer.")
    return cv2.GaussianBlur(image, (kernel_size, kernel_size), sigmaX=0)


def canny_edges(
    image: ImageArray, threshold1: float = 100, threshold2: float = 200
) -> ImageArray:
    """Compute Canny edges from a grayscale image."""
    if threshold1 < 0 or threshold2 < 0 or threshold1 >= threshold2:
        raise ValueError("Require 0 <= threshold1 < threshold2.")
    return cv2.Canny(to_grayscale(image), threshold1, threshold2)


def binary_threshold(image: ImageArray, threshold: float = 127) -> ImageArray:
    """Apply a binary threshold to a grayscale image."""
    if not 0 <= threshold <= 255:
        raise ValueError("threshold must be between 0 and 255.")
    _, result = cv2.threshold(
        to_grayscale(image), threshold, 255, cv2.THRESH_BINARY
    )
    return result
