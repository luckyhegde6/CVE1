"""Smoke tests for the Tkinter layer.

Skipped when tkinter is unavailable (some Linux CI images) or when no display
is present; the pure logic is covered by ``tests/test_playground.py``.
"""

import pytest


def test_gui_constructs_and_destroys() -> None:
    tkinter = pytest.importorskip("tkinter")
    from cve1.gui import ImagePlayground

    try:
        root = tkinter.Tk()
    except tkinter.TclError:
        pytest.skip("no display available")
    root.withdraw()
    try:
        app = ImagePlayground(root)
        root.update_idletasks()
        assert app.operation.get() == "grayscale"
        assert app.parameter_values == {}
    finally:
        root.destroy()


def test_gui_rebuilds_parameters_for_selected_operation() -> None:
    tkinter = pytest.importorskip("tkinter")
    from cve1.gui import ImagePlayground

    try:
        root = tkinter.Tk()
    except tkinter.TclError:
        pytest.skip("no display available")
    root.withdraw()
    try:
        app = ImagePlayground(root)
        app.select_operation("canny edges")
        assert set(app.parameter_values) == {"threshold1", "threshold2"}
    finally:
        root.destroy()
