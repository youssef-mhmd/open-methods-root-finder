"""Manim videos of the root-finding methods, driven by the app's own solvers.

No Tkinter here: the GUI's "Make Video" button and the `methods-root-finder-video` command
both call `render.make_videos`. `problem.py` does not import Manim, so it is cheap to import.
"""
