"""What the plots show, and the matplotlib figures for Save Plot and the PDF report.

The web page draws its own interactive plots from ``step_lines`` and ``plot_window``. The figures
here are the same pictures as files. Moved here from the old gui/plot_panel.py, gui/compare_panel.py
and gui/theme.py, without the Tkinter parts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from ..core.parser import ParsedFunction
from ..core.result import Result
from .compare import error_series

MAX_STEP_LINES = 20  # long runs (cycles, max iterations) would otherwise smear the plot
RUNAWAY_FACTOR = 1e3  # iterates further than this times the start scale are left out of the view
# The same colours as the web page (light theme), so the files match the screen.
METHOD_COLORS = {
    "Newton-Raphson": "#c2410c",
    "Secant": "#15803d",
    "Modified Secant": "#7c3aed",
    "Bisection": "#a16207",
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


def y_limits(ys: np.ndarray, extra: list[float]) -> tuple[float, float] | None:
    """Robust y-range: ignores spikes near poles (e.g. tan(x)) by using percentiles."""
    finite = ys[np.isfinite(ys)]
    if finite.size == 0:
        return None
    lo, hi = np.percentile(finite, [2, 98])
    lo, hi = min(lo, 0.0, *extra), max(hi, 0.0, *extra)
    pad = (hi - lo) * 0.08 or 1.0
    return lo - pad, hi + pad


def sample(func: ParsedFunction, lo: float, hi: float, n: int = 600) -> tuple[list[float], list[float | None]]:
    """f(x) at n points of [lo, hi]; None where f is undefined or infinite (the line breaks there)."""
    xs = np.linspace(lo, hi, n)
    with np.errstate(all="ignore"):
        ys = np.asarray(func.f_vec(xs), dtype=float)
    return xs.tolist(), [float(y) if math.isfinite(y) else None for y in ys]


@dataclass(frozen=True)
class Palette:
    bg: str
    fg: str
    axis: str
    grid: str
    curve: str
    root: str


LIGHT = Palette(bg="#ffffff", fg="#171717", axis="#525252", grid="#e5e5e5", curve="#171717", root="#1d4ed8")
DARK = Palette(bg="#19191b", fg="#ededed", axis="#a1a1a6", grid="#2e2e31", curve="#ededed", root="#7aa2f7")


def _style(figure: Figure, ax: Axes, p: Palette) -> None:
    figure.set_facecolor(p.bg)
    ax.set_facecolor(p.bg)
    ax.tick_params(colors=p.axis, which="both")
    for spine in ax.spines.values():
        spine.set_color(p.grid)
    for label in (ax.xaxis.label, ax.yaxis.label, ax.title):
        label.set_color(p.fg)
    ax.grid(True, which="both", color=p.grid, linewidth=0.8)
    legend = ax.get_legend()
    if legend:
        legend.get_frame().set_facecolor(p.bg)
        legend.get_frame().set_edgecolor(p.grid)
        for text in legend.get_texts():
            text.set_color(p.fg)


def function_figure(func: ParsedFunction, results: list[Result], starts: list[float], dark: bool = False) -> Figure:
    """f(x) with each method's tangent or secant lines and the root (the plot on the page)."""
    p = DARK if dark else LIGHT
    fig = Figure(figsize=(8, 4.5), dpi=100, layout="tight")
    ax = fig.add_subplot()
    lo, hi = plot_window(results, starts)
    xs = np.linspace(lo, hi, 1000)
    with np.errstate(all="ignore"):
        ys = np.asarray(func.f_vec(xs), dtype=float)
    iterate_ys = [it.fx for r in results for it in r.iterations[:MAX_STEP_LINES] if lo <= it.x <= hi]
    limits = y_limits(ys, iterate_ys)
    ax.axhline(0, color=p.axis, linewidth=0.9)
    ax.plot(xs, ys, color=p.curve, linewidth=2, label=f"f(x) = {func.text}")

    labelled_roots: list[float] = []
    for result in results:
        color = METHOD_COLORS.get(result.method, p.fg)
        for n, points in enumerate(step_lines(result, x_range=(lo, hi))):
            label = f"{result.method} {STEP_LABELS.get(result.method, 'tangent lines')}" if n == 0 else None
            px, py = zip(*points)
            if len(points) == 1:
                ax.plot(px, py, "x", color=color, markersize=7, label=label)
            else:
                ax.plot(px, py, "-", color=color, alpha=0.85, linewidth=1.2, label=label)
                ax.plot(px[:-1], py[:-1], "o", color=color, markersize=4)
            x_next = points[-1][0]
            with np.errstate(all="ignore"):
                y_next = float(np.asarray(func.f_vec(np.array([x_next])), dtype=float)[0])
            if math.isfinite(y_next):
                ax.plot([x_next, x_next], [0.0, y_next], ":", color=color, linewidth=1)
        if result.root is None:
            continue
        label = None
        if not any(abs(result.root - r) <= 1e-6 * max(1.0, abs(r)) for r in labelled_roots):
            labelled_roots.append(result.root)
            label = f"root ≈ {result.root:.6g}"
        ax.plot([result.root], [0.0], "o", color=p.root, markersize=8, zorder=5, label=label)

    ax.set_xlim(lo, hi)
    if limits:
        ax.set_ylim(*limits)
    ax.set_xlabel("x")
    ax.set_ylabel("f(x)")
    ax.set_title(" vs ".join(r.method for r in results) or "f(x)")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize="small", borderaxespad=0)
    _style(fig, ax, p)
    return fig


def convergence_figure(results: list[Result], dark: bool = False) -> Figure:
    """Error against iteration on a log scale, one line per method (the Comparison chart)."""
    p = DARK if dark else LIGHT
    fig = Figure(figsize=(8, 3.5), dpi=100, layout="tight")
    ax = fig.add_subplot()
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Error (%)")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    plotted = False
    for r in results:
        iters, errors = error_series(r)
        if iters:
            ax.semilogy(iters, errors, "o-", color=METHOD_COLORS.get(r.method, p.fg), label=r.method, markersize=4)
            plotted = True
    if plotted:
        ax.legend(fontsize="small", loc="center left", bbox_to_anchor=(1.01, 0.5))
        ax.set_title("Convergence: error vs iteration")
    else:
        ax.set_yscale("log")
        ax.set_title("No errors to compare")
    _style(fig, ax, p)
    return fig
