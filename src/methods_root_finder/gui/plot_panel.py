"""Function plot with tangent (Newton) or secant lines for each iteration (PRD 6.4)."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk

import numpy as np
from matplotlib import cbook
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from PIL import Image, ImageTk
from matplotlib.figure import Figure

from ..core.parser import ParsedFunction
from ..core.result import Result
from . import theme

MAX_STEP_LINES = 20  # long runs (cycles, max iterations) would otherwise smear the plot
RUNAWAY_FACTOR = 1e3  # iterates further than this times the start scale are left out of the view
METHOD_COLORS = {
    "Newton-Raphson": "tab:orange",
    "Secant": "tab:green",
    "Modified Secant": "tab:purple",
    "Bisection": "tab:brown",
}
STEP_LABELS = {"Secant": "secant lines", "Modified Secant": "secant lines", "Bisection": "midpoints"}

Point = tuple[float, float]


def step_lines(
    result: Result, cap: int = MAX_STEP_LINES, x_range: tuple[float, float] | None = None
) -> list[tuple[Point, ...]]:
    """Points to join for each iteration.

    Newton and Modified Secant: (x, f(x)) -> (x_next, 0), the tangent or its
    estimate. Secant: (x_prev, f(x_prev)) -> (x, f(x)) -> (x_next, 0), the secant
    line extended to the x-axis. Bisection: just the midpoint (x_r, 0).
    With x_range, iterations whose x(i) lies outside it are skipped: from a runaway
    iterate the line would only be a flat streak across the plot.
    """
    lines: list[tuple[Point, ...]] = []
    for it in result.iterations[:cap]:
        if x_range is not None and not x_range[0] <= it.x <= x_range[1]:
            continue
        if result.method == "Bisection":
            lines.append(((it.x_next, 0.0),))
        elif it.x_prev is not None and it.fx_prev is not None:
            lines.append(((it.x_prev, it.fx_prev), (it.x, it.fx), (it.x_next, 0.0)))
        else:
            lines.append(((it.x, it.fx), (it.x_next, 0.0)))
    return lines


def plot_window(results: list[Result], starts: list[float]) -> tuple[float, float]:
    """x-range that shows the starting values, the iterates and the root, padded."""
    scale = max([1.0, *(abs(s) for s in starts)])
    xs = list(starts)
    for result in results:
        for it in result.iterations:
            xs.extend(v for v in (it.x_prev, it.x, it.x_next) if v is not None)
        if result.root is not None:
            xs.append(result.root)
    xs = [x for x in xs if math.isfinite(x) and abs(x) <= RUNAWAY_FACTOR * scale] or [0.0]
    lo, hi = min(xs), max(xs)
    pad = max((hi - lo) * 0.15, 0.5)
    return lo - pad, hi + pad


def _y_limits(ys: np.ndarray, extra: list[float]) -> tuple[float, float] | None:
    """Robust y-range: ignores spikes near poles (e.g. tan(x)) by using percentiles."""
    finite = ys[np.isfinite(ys)]
    if finite.size == 0:
        return None
    lo, hi = np.percentile(finite, [2, 98])
    lo, hi = min(lo, 0.0, *extra), max(hi, 0.0, *extra)
    pad = (hi - lo) * 0.08 or 1.0
    return lo - pad, hi + pad


class PlotPanel(ttk.Frame):
    """Embedded matplotlib figure with the standard zoom/pan toolbar."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self._last: tuple[ParsedFunction, list[Result], list[float]] | None = None
        self._toolbar_palette: theme.Palette | None = None
        self.figure = Figure(figsize=(6, 4), dpi=100, layout="tight")
        self.axes = self.figure.add_subplot()
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.toolbar = NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False)
        self.toolbar.update()
        self.toolbar.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)
        self.clear()

    def clear(self) -> None:
        self._last = None
        self.axes.clear()
        self.axes.set_xlabel("x")
        self.axes.set_ylabel("f(x)")
        self.axes.grid(True, alpha=0.3)
        self.axes.set_title("Enter a function and press Solve")
        self._finish()

    def redraw(self) -> None:
        """Draw the last plot again, e.g. after a theme change."""
        if self._last:
            self.draw(*self._last)
        else:
            self.clear()

    def draw(self, func: ParsedFunction, results: list[Result], starts: list[float]) -> None:
        self._last = (func, results, starts)
        ax = self.axes
        ax.clear()
        lo, hi = plot_window(results, starts)
        xs = np.linspace(lo, hi, 1000)
        ys = func.f_vec(xs)

        iterate_ys = [it.fx for r in results for it in r.iterations[:MAX_STEP_LINES] if lo <= it.x <= hi]
        limits = _y_limits(ys, iterate_ys)
        ax.axhline(0, color=theme.current().axis, linewidth=0.9)
        ax.plot(xs, ys, color="tab:blue", linewidth=2, label=f"f(x) = {func.text}")

        labelled_roots: list[float] = []
        for result in results:
            self._draw_steps(func, result, (lo, hi))
            if result.root is None:
                continue
            # Several methods usually land on the same root: list it in the legend once.
            # (A legend entry, not an annotation, so the legend can never cover it.)
            label = None
            if not any(abs(result.root - r) <= 1e-6 * max(1.0, abs(r)) for r in labelled_roots):
                labelled_roots.append(result.root)
                label = f"root ≈ {result.root:.6g}"
            ax.plot([result.root], [0.0], "o", color="red", markersize=8, zorder=5, label=label)

        ax.set_xlim(lo, hi)
        if limits:
            ax.set_ylim(*limits)
        ax.set_xlabel("x")
        ax.set_ylabel("f(x)")
        ax.grid(True, alpha=0.3)
        ax.set_title(" vs ".join(r.method for r in results) or "f(x)")
        # Outside the axes on the right, so it never hides the curve or the iterates.
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize="small", borderaxespad=0)
        self._finish()

    def _finish(self) -> None:
        theme.style_axes(self.figure, [self.axes])
        if self._toolbar_palette is not theme.current():
            self._toolbar_palette = theme.current()
            theme.recolor_tk(self.toolbar)
            self._recolor_icons(theme.current().fg)
        self.canvas.draw_idle()

    def _recolor_icons(self, color: str) -> None:
        """Paint the toolbar icons in the theme's text colour so they show on dark backgrounds.

        matplotlib's own recolouring only swaps pure-black pixels, which misses most of
        the anti-aliased high-DPI icons. This keeps each icon's alpha shape and fills it
        with ``color``. It uses private toolbar attributes; if they change, the icons
        just keep matplotlib's colours.
        """
        try:
            size = self.toolbar.winfo_pixels("18p")
            rgb = tuple(v // 257 for v in self.toolbar.winfo_rgb(color))
            for button in self.toolbar._buttons.values():
                if button._image_file is None:
                    continue
                path = cbook._get_data_path("images", button._image_file)
                large = path.with_name(path.name.replace(".png", "_large.png"))
                with Image.open(large if size > 24 and large.exists() else path) as im:
                    data = np.asarray(im.convert("RGBA")).copy()
                data[..., :3] = rgb
                icon = ImageTk.PhotoImage(Image.fromarray(data).resize((size, size)), master=self.toolbar)
                data[..., 3] = data[..., 3] // 3
                dim = ImageTk.PhotoImage(Image.fromarray(data).resize((size, size)), master=self.toolbar)
                button._themed_icon, button._themed_icon_dim = icon, dim  # Tk keeps no reference itself
                options = {"image": icon}
                if isinstance(button, tk.Checkbutton):
                    options["selectimage"] = icon
                button.configure(**options)
            self._hook_history_buttons()
            self.toolbar.set_history_buttons()
        except (AttributeError, OSError, tk.TclError):
            pass

    def _hook_history_buttons(self) -> None:
        """Show unavailable Back/Forward as dimmed icons instead of Tk's disabled stipple.

        On Windows Tk stipples a disabled image button, which fills the whole button
        with a checkerboard on dark backgrounds. The buttons stay enabled instead:
        with no history, matplotlib's back() and forward() do nothing.
        """
        if getattr(self.toolbar, "_history_hooked", False):
            return
        original = self.toolbar.set_history_buttons

        def set_history_buttons() -> None:
            original()
            for name in ("Back", "Forward"):
                button = self.toolbar._buttons.get(name)
                if button is None or not hasattr(button, "_themed_icon"):
                    continue
                available = str(button.cget("state")) != "disabled"
                button.configure(state="normal", image=button._themed_icon if available else button._themed_icon_dim)

        self.toolbar.set_history_buttons = set_history_buttons
        self.toolbar._history_hooked = True

    def _draw_steps(self, func: ParsedFunction, result: Result, x_range: tuple[float, float]) -> None:
        color = METHOD_COLORS.get(result.method, "tab:purple")
        for n, points in enumerate(step_lines(result, x_range=x_range)):
            label = f"{result.method} {STEP_LABELS.get(result.method, 'tangent lines')}" if n == 0 else None
            px, py = zip(*points)
            if len(points) == 1:  # Bisection midpoint: a marker on the axis
                self.axes.plot(px, py, "x", color=color, markersize=7, label=label)
            else:
                self.axes.plot(px, py, "-", color=color, alpha=0.8, linewidth=1.2, label=label)
                self.axes.plot(px[:-1], py[:-1], "o", color=color, markersize=4)
            # Dotted drop from the new estimate on the axis up to the curve.
            x_next = points[-1][0]
            y_next = float(func.f_vec(np.array([x_next]))[0])
            if math.isfinite(y_next):
                self.axes.plot([x_next, x_next], [0.0, y_next], ":", color=color, linewidth=1)
