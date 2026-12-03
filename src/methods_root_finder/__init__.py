"""Open Methods Root Finder: Newton-Raphson and Secant with a Tkinter GUI."""


def main() -> None:
    """Start the desktop app (entry point for `uv run methods-root-finder`)."""
    import multiprocessing
    import sys

    # Video rendering uses worker processes. In the PyInstaller exe each worker starts the
    # exe again; freeze_support() makes it run the worker task instead of opening a window.
    multiprocessing.freeze_support()

    if len(sys.argv) > 1 and sys.argv[1] == "--make-video":
        # The exe can render videos without opening the window, with the same
        # options as `methods-root-finder-video`, e.g. --make-video "cos x = x" --x0 1
        from .animation.cli import main as video_main

        video_main(sys.argv[2:])
        return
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
