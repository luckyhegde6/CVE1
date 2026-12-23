"""Capture the Tkinter playground screenshots used by the wiki.

Windows only: the script shows the real window and grabs it with Pillow's
ImageGrab. Run it from an interactive desktop session:

    python scripts/capture_gui_screenshots.py [input-image]

It writes ``assets/wiki/gui-*.png`` and a sample result to ``outputs/``.
"""

from __future__ import annotations

import argparse
import ctypes
import sys
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

from cve1.gui import ImagePlayground
from cve1.image_io import load_image, save_image
from cve1.playground import apply_operation

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = REPOSITORY_ROOT / "assets" / "wiki"
DEFAULT_IMAGE = REPOSITORY_ROOT / "data" / "input" / "sample.jpg"
DWMWA_EXTENDED_FRAME_BOUNDS = 9


def enable_dpi_awareness() -> None:
    """Keep Tk and the screenshot coordinates in the same pixel space."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        pass


def window_rectangle(root: tk.Tk) -> tuple[int, int, int, int]:
    """Return the visible window bounds, excluding the resize shadow."""
    hwnd = int(root.wm_frame(), 16)
    rect = wintypes.RECT()
    try:
        ctypes.windll.dwmapi.DwmGetWindowAttribute(
            wintypes.HWND(hwnd),
            DWMWA_EXTENDED_FRAME_BOUNDS,
            ctypes.byref(rect),
            ctypes.sizeof(rect),
        )
    except (AttributeError, OSError):
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect.left, rect.top, rect.right, rect.bottom


def capture(root: tk.Tk, name: str) -> None:
    """Grab the current window contents and save them under assets/wiki."""
    root.update()
    time.sleep(0.5)
    left, top, right, bottom = window_rectangle(root)
    image = ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True)
    path = OUTPUT_DIR / name
    image.save(path)
    print(f"{path.relative_to(REPOSITORY_ROOT)} {image.size}")


def main() -> int:
    """Capture the four walkthrough screenshots and return an exit code."""
    if sys.platform != "win32":
        print("This script captures a native window and requires Windows.")
        return 1
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("image", nargs="?", default=str(DEFAULT_IMAGE))
    args = parser.parse_args()

    enable_dpi_awareness()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    root.title("CVE1 Image Playground")
    root.geometry("780x740+80+40")
    root.attributes("-topmost", True)
    app = ImagePlayground(root)
    app.pack(fill="both", expand=True)

    app.source = load_image(args.image)
    app.status.set(f"Loaded {Path(args.image).name}")
    app.refresh()
    capture(root, "gui-01-grayscale.png")

    app.select_operation("gaussian blur")
    app.parameter_values["kernel_size"].set(9)
    app.refresh()
    capture(root, "gui-02-blur.png")

    app.select_operation("canny edges")
    app.parameter_values["threshold1"].set(80)
    app.parameter_values["threshold2"].set(160)
    app.refresh()
    capture(root, "gui-03-edges.png")

    values = {name: var.get() for name, var in app.parameter_values.items()}
    result = apply_operation(app.source, app.operation.get(), values)
    destination = save_image(REPOSITORY_ROOT / "outputs" / "sample-edges.png", result)
    app.status.set(f"Saved {destination.relative_to(REPOSITORY_ROOT)}")
    capture(root, "gui-04-saved.png")

    root.destroy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
