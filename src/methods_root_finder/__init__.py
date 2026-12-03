"""Open Methods Root Finder: Newton-Raphson and Secant with a Tkinter GUI."""


def main() -> None:
    """Start the desktop app (entry point for `uv run methods-root-finder`)."""
    import sys
    import tkinter as tk

    from .gui.app import App

    if sys.platform == "win32":
        try:  # crisp text on high-DPI Windows screens
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass

    root = tk.Tk()
    App(root)
    root.mainloop()
