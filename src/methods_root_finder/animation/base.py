"""Shared pieces of the animations: colours, the axes-plus-table RootScene and helpers.

Kept apart from scenes.py so `manim -a` renders only the real scenes, not this base class.
"""

from __future__ import annotations

import math

import numpy as np
from manim import (
    DOWN, GREY_B, GREY_D, LEFT, RED, RIGHT, UL, UP, WHITE, YELLOW, Axes, Create, Dot, FadeIn, Indicate, Line,
    ManimColor, Scene, Text, VGroup, Write,
)

from methods_root_finder.core.analysis import convergence_order

from methods_root_finder.core.parser import ParsedFunction
from methods_root_finder.core.result import Result
from methods_root_finder.animation.problem import METHODS, Problem, Range, fit_view, solve

Text.set_default(font="Segoe UI")

# The app's plot colours (matplotlib's tab: palette, see gui/plot_panel.py METHOD_COLORS).
METHOD_COLORS = {
    "Newton-Raphson": ManimColor("#ff7f0e"),
    "Secant": ManimColor("#2ca02c"),
    "Modified Secant": ManimColor("#9467bd"),
    "Bisection": ManimColor("#8c564b"),
}
CURVE_COLOR = ManimColor("#1f77b4")
MONO = "Consolas"
TABLE_ROWS = 12  # rows shown before "… n more"
MAX_DRAWN_STEPS = 8  # steps drawn on the plot; the table still lists every one


def fmt(value: float | None, digits: int = 6) -> str:
    """Fixed decimals for table cells; huge values (a diverging run) switch to e-notation."""
    if value is None:
        return "—"
    if not math.isfinite(value) or abs(value) >= 1e6:
        return f"{value:.3e}"
    return f"{value:.{digits}f}"


def tick_text(v: float) -> str:
    return f"{v:.4g}"


def clipped(func: ParsedFunction, lo: float, hi: float):
    """f(x) clipped to [lo, hi], so steep or undefined parts stay on the axes.

    A plain closure, not a Scene method: Manim deep-copies plotted functions.
    """
    f_vec = func.f_vec

    def f(x: float) -> float:
        y = float(f_vec(np.array([x]))[0])
        return min(max(y, lo), hi) if math.isfinite(y) else lo

    return f


class RootScene(Scene):
    """Axes on the left, an iteration table on the right, and helpers to draw steps.

    Set ``problem`` (and ``speed``) on a subclass or instance to animate other inputs.
    The axes fit the problem unless ``x_range``/``y_range`` are given.
    """

    problem: Problem = Problem()
    method: str = "newton"
    speed: float = 1.0  # 2.0 plays everything twice as fast
    x_range: Range | None = None
    y_range: Range | None = None

    def t(self, seconds: float) -> float:
        return seconds / self.speed

    def run(self) -> Result:
        """Solve the problem with this scene's method and fit the axes to the result."""
        self.func: ParsedFunction = self.problem.parsed()
        result = solve(self.problem, self.method, self.func)
        if self.x_range is None or self.y_range is None:
            self.x_range, self.y_range = fit_view(self.problem, self.method, result, self.func)
        return result

    def build(self, title: str, subtitle: str = "") -> None:
        heading = Text(title, font_size=36, weight="BOLD").to_corner(UL, buff=0.35)
        formula = Text(f"f(x) = {self.problem.display}", font_size=24, color=GREY_B)
        formula.next_to(heading, DOWN, aligned_edge=LEFT)
        self.header = VGroup(heading, formula)
        if subtitle:
            self.header.add(Text(subtitle, font_size=20, color=GREY_B).next_to(formula, DOWN, aligned_edge=LEFT))
        for mob in self.header:
            if mob.width > 7.8:
                mob.scale_to_fit_width(7.8)
        heading.to_corner(UL, buff=0.35)  # re-stack: scaling shrinks around the centre
        for above, below in zip(self.header, self.header[1:]):
            below.next_to(above, DOWN, aligned_edge=LEFT)

        x0, x1, xs = self.x_range
        y0, y1, ys = self.y_range
        self.axes = Axes(x_range=[x0, x1, xs], y_range=[y0, y1, ys], x_length=7.6, y_length=5.2,
                         tips=False, axis_config={"color": GREY_D, "stroke_width": 2})
        self.axes.to_corner(DOWN + LEFT, buff=0.45)
        # Ticks sit on the axis lines, which may be at the edge when 0 is out of range.
        x_axis_y = min(max(0.0, y0), y1)
        y_axis_x = min(max(0.0, x0), x1)
        ticks = VGroup()
        for v in np.arange(x0, x1 + xs / 2, xs):
            if abs(v - y_axis_x) > xs / 2:
                ticks.add(Text(tick_text(v), font_size=16, color=GREY_B)
                          .next_to(self.axes.c2p(v, x_axis_y), DOWN, buff=0.12))
        for v in np.arange(y0, y1 + ys / 2, ys):
            if abs(v - x_axis_y) > ys / 2:
                ticks.add(Text(tick_text(v), font_size=16, color=GREY_B)
                          .next_to(self.axes.c2p(y_axis_x, v), LEFT, buff=0.12))
        self.curve = self.axes.plot(clipped(self.func, y0, y1), x_range=[x0, x1, (x1 - x0) / 400],
                                    color=CURVE_COLOR, stroke_width=4, use_smoothing=False)
        self.play(FadeIn(self.header), Create(self.axes), FadeIn(ticks), run_time=self.t(1))
        self.play(Create(self.curve), run_time=self.t(1.5))

        self.table_rows = VGroup()
        self.table_anchor = RIGHT * 1.35 + UP * 2.2
        self.rows_added = 0
        self.last_label_x: float | None = None

    def p(self, x: float, y: float = 0.0):
        """Scene point for (x, y), with y clamped to the plot."""
        y0, y1 = self.y_range[0], self.y_range[1]
        return self.axes.c2p(x, min(max(y, y0), y1))

    def in_view(self, x: float) -> bool:
        return math.isfinite(x) and self.x_range[0] <= x <= self.x_range[1]

    def table_header(self, columns: str) -> None:
        head = Text(columns, font=MONO, font_size=17, color=YELLOW).move_to(self.table_anchor, aligned_edge=LEFT)
        self.table_rows.add(head)
        self.play(FadeIn(head), run_time=self.t(0.5))

    def add_row(self, text: str, total: int, color=WHITE) -> None:
        """Add a table row; past TABLE_ROWS rows, one '… n more' line replaces the rest."""
        self.rows_added += 1
        if self.rows_added > TABLE_ROWS + 1:
            return
        if self.rows_added == TABLE_ROWS + 1 and total > TABLE_ROWS + 1:
            text, color = f"    … {total - TABLE_ROWS} more steps", GREY_B
        row = Text(text, font=MONO, font_size=17, color=color)
        row.next_to(self.table_rows[-1], DOWN, aligned_edge=LEFT, buff=0.14)
        self.table_rows.add(row)
        self.play(FadeIn(row, shift=0.1 * DOWN), run_time=self.t(0.4))

    def line_through(self, x: float, y: float, slope: float, color) -> Line:
        """The line y = y0 + slope (t - x) across the plot, clipped to the y range."""
        lo, hi = self.x_range[0], self.x_range[1]
        ys = self.y_range
        pts = [[t, y + slope * (t - x)] for t in (lo, hi)]
        if slope != 0:  # clip each end to the y range
            for k, (t, v) in enumerate(pts):
                if v < ys[0] or v > ys[1]:
                    edge = ys[0] if v < ys[0] else ys[1]
                    pts[k] = [x + (edge - y) / slope, edge]
        return Line(self.axes.c2p(*pts[0]), self.axes.c2p(*pts[1]), color=color, stroke_width=3)

    def x_label(self, i: int, x: float) -> VGroup:
        """Label x(i) under the axis, unless it would sit on top of the previous label."""
        here = self.p(x)[0]
        if self.last_label_x is not None and abs(here - self.last_label_x) < 0.45:
            return VGroup()
        self.last_label_x = here
        return VGroup(Text(f"x{i}", font_size=18, color=YELLOW).next_to(self.p(x), DOWN, buff=0.15))

    def off_screen(self, i: int, x: float) -> Text:
        """An arrow label at the plot edge for an iterate outside the x range."""
        right = not math.isfinite(x) or x > self.x_range[1]
        edge = self.x_range[1] if right else self.x_range[0]
        text = f"x{i} = {x:.3g} →" if right else f"← x{i} = {x:.3g}"
        label = Text(text, font_size=20, color=YELLOW).next_to(self.p(edge), UP, buff=0.3)
        return label.shift(LEFT * 0.6 if right else RIGHT * 0.6)

    def too_small(self, a: float, b: float) -> bool:
        """True when a step from a to b is too small to see on the plot."""
        return abs(self.p(b)[0] - self.p(a)[0]) < 0.08

    def finish(self, result: Result, extra: str = "") -> None:
        color = METHOD_COLORS.get(result.method, WHITE)
        if result.converged:
            text = f"root ≈ {result.root:.10f}   ({len(result.iterations)} iterations)"
        else:
            text = result.message.replace(". ", ".\n")  # one sentence per line
            color = RED
        if extra:
            text += f"\n{extra}"
        banner = Text(text, font_size=22, color=color, line_spacing=0.8)
        if banner.width > 5.6:
            banner.scale_to_fit_width(5.6)
        banner.move_to(RIGHT * 4.15 + DOWN * 2.75)
        self.play(Write(banner), run_time=self.t(1))
        if result.converged and self.in_view(result.root):
            self.play(Indicate(Dot(self.p(result.root), color=YELLOW, radius=0.1), scale_factor=2),
                      run_time=self.t(1))
        self.wait(self.t(2))


def order_note(order: float | None, expected: str) -> str:
    return f"order ≈ {order:.2f}  ({expected})" if order is not None else ""


class MethodScene(RootScene):
    """Common shape of the four method scenes: title, table, steps, end banner."""

    title = ""
    subtitle = ""
    columns = ""
    expected_order = ""
    note: str | None = None  # None: show the estimated convergence order

    def construct(self):
        result = self.run()
        self.build(self.title, self.subtitle)
        self.color = METHOD_COLORS[result.method]
        self.table_header(self.columns)
        if not result.iterations:
            self.show_start()
        drawn, stopped = 0, False
        total = len(result.iterations)
        for it in result.iterations:
            self.add_row(self.row(it), total)
            if stopped or drawn >= MAX_DRAWN_STEPS or self.too_small(it.x, it.x_next):
                continue
            stopped = not self.draw_step(it)
            drawn += 1
        if self.note is not None:
            note = self.note
        elif result.converged:  # an order estimate means nothing for a failed run
            note = order_note(convergence_order(result), self.expected_order)
        else:
            note = ""
        self.finish(result, note)

    def row(self, it) -> str:
        raise NotImplementedError

    def draw_step(self, it) -> bool:
        """Animate one step. Return False when it left the plot (later steps are not drawn)."""
        raise NotImplementedError

    def show_start(self) -> None:
        """Shown when the method stopped before its first step."""
        x = self.problem.x0
        if self.in_view(x):
            self.play(FadeIn(Dot(self.p(x), color=self.color)), run_time=self.t(0.5))

    def land(self, i: int, x_next: float) -> tuple[VGroup, bool]:
        """The dot and label for x(i), or an arrow label when it is off the plot."""
        if self.in_view(x_next):
            return VGroup(Dot(self.p(x_next), color=YELLOW), self.x_label(i, x_next)), True
        return VGroup(self.off_screen(i, x_next)), False

    def trail_step(self, *parts) -> None:
        """Fade the previous steps so the newest one stands out."""
        if not hasattr(self, "trail"):
            self.trail = VGroup()
        self.play(self.trail.animate.set_opacity(0.15), run_time=self.t(0.3))
        self.trail.add(*parts)


class ProblemScene(Scene):
    problem: Problem = Problem()  # x³ − 2x − 5, x0 = 3.5, x(-1) = a = 1
    speed: float = 1.0

    def t(self, seconds: float) -> float:
        return seconds / self.speed

    def results(self) -> list[Result]:
        func = self.problem.parsed()
        return [solve(self.problem, m, func) for m in METHODS]

    def heading(self, title: str) -> VGroup:
        head = Text(title, font_size=34, weight="BOLD").to_corner(UL, buff=0.35)
        sub = Text(f"f(x) = {self.problem.display},  x0 = {self.problem.x0:g},  "
                   f"x(-1) / a = {self.problem.x_prev:g}", font_size=20, color=GREY_B)
        sub.next_to(head, DOWN, aligned_edge=LEFT)
        return VGroup(head, sub)
