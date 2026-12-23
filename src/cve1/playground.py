"""Pure helpers behind the desktop image playground.

The Tkinter layer in :mod:`cve1.gui` only wires widgets to these functions so
the operation registry and conversions stay testable without a display.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

import cv2
from PIL import Image

from cve1.image_io import ImageArray
from cve1.processing import (
    apply_clahe,
    binary_threshold,
    canny_edges,
    equalize_histogram,
    gaussian_blur,
    to_grayscale,
)


@dataclass(frozen=True)
class Parameter:
    """A numeric control exposed for an operation."""

    name: str
    label: str
    default: float
    minimum: float
    maximum: float
    step: float = 1.0
    integer: bool = False

    def coerce(self, value: float) -> int | float:
        """Convert a raw control value to the argument type the operation expects."""
        if not self.minimum <= value <= self.maximum:
            raise ValueError(
                f"{self.name} must be between {self.minimum} and {self.maximum}."
            )
        return int(round(value)) if self.integer else float(value)


@dataclass(frozen=True)
class Operation:
    """A named image operation with its tunable parameters."""

    name: str
    function: Callable[..., ImageArray]
    parameters: tuple[Parameter, ...] = ()


OPERATIONS: dict[str, Operation] = {
    operation.name: operation
    for operation in (
        Operation("grayscale", to_grayscale),
        Operation(
            "gaussian blur",
            gaussian_blur,
            (
                Parameter(
                    "kernel_size",
                    "Kernel",
                    default=5,
                    minimum=1,
                    maximum=31,
                    step=2,
                    integer=True,
                ),
            ),
        ),
        Operation(
            "canny edges",
            canny_edges,
            (
                Parameter("threshold1", "Low threshold", 100, 0, 255),
                Parameter("threshold2", "High threshold", 200, 0, 255),
            ),
        ),
        Operation(
            "binary threshold",
            binary_threshold,
            (Parameter("threshold", "Threshold", 127, 0, 255),),
        ),
        Operation("equalize histogram", equalize_histogram),
        Operation(
            "clahe",
            apply_clahe,
            (Parameter("clip_limit", "Clip limit", 2.0, 0.1, 10.0, step=0.1),),
        ),
    )
}

OPERATION_NAMES: tuple[str, ...] = tuple(OPERATIONS)


def apply_operation(
    image: ImageArray, name: str, values: Mapping[str, float] | None = None
) -> ImageArray:
    """Apply a named operation using the supplied control values."""
    if name not in OPERATIONS:
        raise ValueError(f"Unknown operation: {name}")
    operation = OPERATIONS[name]
    supplied = values or {}
    arguments = {
        parameter.name: parameter.coerce(
            supplied.get(parameter.name, parameter.default)
        )
        for parameter in operation.parameters
    }
    return operation.function(image, **arguments)


def to_pil_image(image: ImageArray) -> Image.Image:
    """Convert an OpenCV BGR or grayscale array to a Pillow RGB image."""
    if image.ndim == 2:
        rgb = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
    elif image.ndim == 3 and image.shape[2] == 3:
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    else:
        raise ValueError(f"Unsupported image shape: {image.shape}")
    return Image.fromarray(rgb)


def fit_dimensions(
    width: int, height: int, max_width: int, max_height: int
) -> tuple[int, int]:
    """Scale a size down to fit a box while preserving aspect ratio."""
    if width <= 0 or height <= 0 or max_width <= 0 or max_height <= 0:
        raise ValueError("Dimensions must be positive.")
    scale = min(max_width / width, max_height / height, 1.0)
    return max(1, int(width * scale)), max(1, int(height * scale))
