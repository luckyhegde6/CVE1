"""Tkinter desktop GUI for the CVE1 image playground."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from cve1.image_io import ImageArray, load_image, save_image
from cve1.playground import (
    OPERATION_NAMES,
    OPERATIONS,
    apply_operation,
    fit_dimensions,
    to_pil_image,
)

CANVAS_SIZE = (720, 540)
IMAGE_FILETYPES = [
    ("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff"),
    ("All files", "*.*"),
]
SAVE_FILETYPES = [("PNG image", "*.png"), ("JPEG image", "*.jpg")]


class ImagePlayground(ttk.Frame):
    """Load an image, tune an operation, preview it and save the result."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=8)
        self.source: ImageArray | None = None
        self.preview: ImageTk.PhotoImage | None = None
        self.parameter_values: dict[str, tk.DoubleVar] = {}
        self.operation = tk.StringVar(value=OPERATION_NAMES[0])
        self.status = tk.StringVar(value="Open an image to begin.")
        self._build_widgets()

    def _build_widgets(self) -> None:
        toolbar = ttk.Frame(self)
        toolbar.grid(row=0, column=0, sticky="ew")
        ttk.Button(toolbar, text="Open image...", command=self.open_image).pack(
            side="left"
        )
        ttk.Button(toolbar, text="Save result...", command=self.save_result).pack(
            side="left", padx=(6, 0)
        )
        ttk.Label(toolbar, text="Operation").pack(side="left", padx=(18, 6))
        selector = ttk.Combobox(
            toolbar,
            values=OPERATION_NAMES,
            textvariable=self.operation,
            state="readonly",
            width=20,
        )
        selector.pack(side="left")
        selector.bind("<<ComboboxSelected>>", lambda _event: self._rebuild_parameters())

        self.parameter_frame = ttk.LabelFrame(self, text="Parameters", padding=6)
        self.parameter_frame.grid(row=1, column=0, sticky="ew", pady=(8, 0))

        self.canvas = tk.Canvas(
            self,
            width=CANVAS_SIZE[0],
            height=CANVAS_SIZE[1],
            background="#1e1e1e",
            highlightthickness=0,
        )
        self.canvas.grid(row=2, column=0, pady=(8, 0))

        ttk.Label(self, textvariable=self.status, anchor="w").grid(
            row=3, column=0, sticky="ew", pady=(6, 0)
        )
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._rebuild_parameters()

    def select_operation(self, name: str) -> None:
        """Select an operation by name and rebuild its controls."""
        if name not in OPERATIONS:
            raise ValueError(f"Unknown operation: {name}")
        self.operation.set(name)
        self._rebuild_parameters()

    def _rebuild_parameters(self) -> None:
        for child in self.parameter_frame.winfo_children():
            child.destroy()
        self.parameter_values.clear()
        parameters = OPERATIONS[self.operation.get()].parameters
        if not parameters:
            ttk.Label(self.parameter_frame, text="No parameters.").pack(side="left")
        for column, parameter in enumerate(parameters):
            ttk.Label(self.parameter_frame, text=parameter.label).grid(
                row=0, column=column * 2, padx=(0, 6)
            )
            variable = tk.DoubleVar(value=parameter.default)
            spinbox = ttk.Spinbox(
                self.parameter_frame,
                from_=parameter.minimum,
                to=parameter.maximum,
                increment=parameter.step,
                textvariable=variable,
                width=8,
                command=self.refresh,
            )
            spinbox.grid(row=0, column=column * 2 + 1, padx=(0, 18))
            spinbox.bind("<Return>", lambda _event: self.refresh())
            spinbox.bind("<FocusOut>", lambda _event: self.refresh())
            self.parameter_values[parameter.name] = variable
        self.refresh()

    def open_image(self) -> None:
        """Ask for an image path and load it as the new source."""
        path = filedialog.askopenfilename(title="Open image", filetypes=IMAGE_FILETYPES)
        if not path:
            return
        try:
            self.source = load_image(path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not open image", str(error))
            return
        self.status.set(f"Loaded {Path(path).name}")
        self.refresh()

    def _current_result(self) -> ImageArray | None:
        if self.source is None:
            return None
        values = {
            name: variable.get() for name, variable in self.parameter_values.items()
        }
        try:
            return apply_operation(self.source, self.operation.get(), values)
        except ValueError as error:
            self.status.set(f"Invalid parameters: {error}")
            return None

    def refresh(self) -> None:
        """Recompute the preview for the current operation and parameters."""
        result = self._current_result()
        if result is None:
            return
        self._show(result)
        self.status.set(f"{self.operation.get()} applied to the preview.")

    def _show(self, image: ImageArray) -> None:
        picture = to_pil_image(image)
        width, height = fit_dimensions(
            picture.width,
            picture.height,
            CANVAS_SIZE[0] - 8,
            CANVAS_SIZE[1] - 8,
        )
        picture = picture.resize((width, height), Image.Resampling.LANCZOS)
        self.preview = ImageTk.PhotoImage(picture)
        self.canvas.delete("all")
        self.canvas.create_image(
            CANVAS_SIZE[0] // 2,
            CANVAS_SIZE[1] // 2,
            image=self.preview,
        )

    def save_result(self) -> None:
        """Ask for a destination and write the processed image."""
        result = self._current_result()
        if result is None:
            if self.source is None:
                messagebox.showinfo("No image", "Open an image first.")
            return
        path = filedialog.asksaveasfilename(
            title="Save result",
            defaultextension=".png",
            filetypes=SAVE_FILETYPES,
        )
        if not path:
            return
        try:
            destination = save_image(path, result)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not save image", str(error))
            return
        self.status.set(f"Saved {destination}")


def main() -> int:
    """Launch the desktop playground and return an exit code."""
    root = tk.Tk()
    root.title("CVE1 Image Playground")
    root.minsize(640, 480)
    ImagePlayground(root).pack(fill="both", expand=True)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
