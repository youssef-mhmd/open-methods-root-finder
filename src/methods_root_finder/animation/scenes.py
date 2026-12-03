"""Manim animations of what the app does, driven by the app's own solvers.

Every point, line and number on screen comes from a real solver ``Result``,
so the videos always match the Iterations table in the app.

For your own function and parameters, use make_video.py:

    uv run --group anim python animations/make_video.py "cos x = x" --method newton --x0 1

The demo scenes below can also be rendered directly (quality: -ql low, -qm 720p, -qh 1080p):

    uv run --group anim manim -qm animations/scenes.py NewtonRaphson
    uv run --group anim manim -qm -a animations/scenes.py          # all of them

Only ``Text`` is used for labels, so no LaTeX installation is needed.
"""

from __future__ import annotations

import math

from manim import (
    BLUE, DOWN, GREY_B, GREY_D, LEFT, RED, RIGHT, UP, YELLOW, Axes, Create, DashedLine, Dot, FadeIn,
    FadeOut, Indicate, Line, Rectangle, Text, Transform, ValueTracker, VGroup, Write, always_redraw,
)

from methods_root_finder.animation.base import METHOD_COLORS, MONO, MethodScene, ProblemScene, RootScene, fmt
from methods_root_finder.core.analysis import convergence_order, find_sign_changes
from methods_root_finder.animation.problem import Problem, fit_y, snap_range



# ----- Newton-Raphson -------------------------------------------------------------------


class NewtonRaphson(MethodScene):
    """Tangent at x(i), follow it down to the x axis: that is x(i+1)."""

    method = "newton"
    title = "Newton-Raphson"
    subtitle = "x(i+1) = x(i) − f(x(i)) / f'(x(i))"
    columns = " i      x(i)       f(x(i))      error %"
    expected_order = "quadratic"

    def row(self, it) -> str:
        return f"{it.i:>2}  {fmt(it.x, 8):>11}  {it.fx:>11.3e}  {fmt(it.error, 4):>10}"

    def draw_step(self, it) -> bool:
        if not self.in_view(it.x):
            return False
        drop = DashedLine(self.p(it.x), self.p(it.x, it.fx), color=GREY_B)
        start, on_curve = Dot(self.p(it.x), color=self.color), Dot(self.p(it.x, it.fx), color=self.color)
        tangent = self.line_through(it.x, it.fx, it.dfx, self.color)
        landing, inside = self.land(it.i + 1, it.x_next)
        self.play(FadeIn(start), Create(drop), FadeIn(on_curve), run_time=self.t(0.7))
        self.play(Create(tangent), run_time=self.t(0.9))
        self.play(FadeIn(landing, scale=1.5), run_time=self.t(0.5))
        self.trail_step(start, drop, on_curve, tangent, landing)
        return inside

    def show_start(self) -> None:
        """Newton stops before step 0 when f'(x0) = 0: draw the flat tangent."""
        x = self.problem.x0
        if not self.in_view(x):
            return
        try:
            fx, dfx = self.func.f(x), self.func.df(x)
        except (ArithmeticError, ValueError):
            super().show_start()
            return
        parts = [Dot(self.p(x), color=self.color), DashedLine(self.p(x), self.p(x, fx), color=GREY_B),
                 Dot(self.p(x, fx), color=self.color)]
        self.play(*[FadeIn(m) for m in parts], run_time=self.t(0.7))
        if dfx == 0:
            flat = self.line_through(x, fx, 0.0, self.color)
            self.play(Create(flat), run_time=self.t(0.8))
            self.play(Indicate(flat, color=RED), run_time=self.t(1))


# ----- Secant ---------------------------------------------------------------------------


class Secant(MethodScene):
    """The line through the last two points replaces the tangent: no derivative needed."""

    method = "secant"
    title = "Secant"
    subtitle = "x(i+1) = x(i) − f(x(i))·(x(i−1) − x(i)) / (f(x(i−1)) − f(x(i)))"
    columns = " i     x(i-1)       x(i)      error %"
    expected_order = "golden ratio 1.618"

    def row(self, it) -> str:
        return f"{it.i:>2}  {fmt(it.x_prev, 7):>10}  {fmt(it.x, 7):>10}  {fmt(it.error, 4):>10}"

    def draw_step(self, it) -> bool:
        if not (self.in_view(it.x) and self.in_view(it.x_prev)):
            return False
        a, b = (it.x_prev, it.fx_prev), (it.x, it.fx)
        dots = VGroup(Dot(self.p(*a), color=self.color), Dot(self.p(*b), color=self.color))
        drops = VGroup(DashedLine(self.p(a[0]), self.p(*a), color=GREY_B),
                       DashedLine(self.p(b[0]), self.p(*b), color=GREY_B))
        line = self.line_through(b[0], b[1], (b[1] - a[1]) / (b[0] - a[0]), self.color)
        landing, inside = self.land(it.i + 1, it.x_next)
        self.play(Create(drops), FadeIn(dots), run_time=self.t(0.7))
        self.play(Create(line), run_time=self.t(0.9))
        self.play(FadeIn(landing, scale=1.5), run_time=self.t(0.5))
        self.trail_step(dots, drops, line, landing)
        return inside


class ModifiedSecant(MethodScene):
    """The slope comes from a small step δ·x: (f(x + δx) − f(x)) / δx."""

    method = "modsecant"
    title = "Modified Secant"
    columns = " i      x(i)        slope      error %"
    problem = Problem(delta=0.15)  # the app's default 0.01 is too small to see
    note = "δ enlarged from the app's 0.01\nso the two points are visible"

    @property
    def subtitle(self) -> str:
        return f"slope ≈ (f(x + δx) − f(x)) / δx,   δ = {self.problem.delta:g}"

    def row(self, it) -> str:
        return f"{it.i:>2}  {fmt(it.x, 7):>10}  {it.dfx:>10.4f}  {fmt(it.error, 4):>10}"

    def draw_step(self, it) -> bool:
        if not self.in_view(it.x):
            return False
        h = self.problem.delta * it.x
        fh = self.func.f(it.x + h)
        p0, p1 = Dot(self.p(it.x, it.fx), color=self.color), Dot(self.p(it.x + h, fh), color=self.color)
        step = Line(self.p(it.x, it.fx), self.p(it.x + h, it.fx), color=GREY_B)
        dlabel = Text("δx", font_size=16, color=GREY_B).next_to(step, DOWN, buff=0.05)
        line = self.line_through(it.x, it.fx, it.dfx, self.color)
        landing, inside = self.land(it.i + 1, it.x_next)
        self.play(FadeIn(p0), FadeIn(p1), Create(step), FadeIn(dlabel), run_time=self.t(0.7))
        self.play(Create(line), run_time=self.t(0.9))
        self.play(FadeIn(landing, scale=1.5), run_time=self.t(0.5))
        self.trail_step(p0, p1, step, dlabel, line, landing)
        return inside


# ----- Bisection ------------------------------------------------------------------------


class Bisection(MethodScene):
    """Keep the half of [a, b] where f still changes sign."""

    method = "bisection"
    title = "Bisection"
    subtitle = "m = (a + b) / 2, keep the half where f changes sign"
    columns = " i       a          b          m"
    expected_order = "linear: the interval halves every step"

    def row(self, it) -> str:
        return f"{it.i:>2}  {fmt(it.x_prev, 6):>9}  {fmt(it.x, 6):>9}  {fmt(it.x_next, 6):>9}"

    def sign(self, x: float, fx: float) -> Text:
        return Text("−" if fx < 0 else "+", font_size=26, color=RED if fx < 0 else BLUE).next_to(self.p(x), UP, buff=0.2)

    def draw_step(self, it) -> bool:
        a, b, m = it.x_prev, it.x, it.x_next
        band = Rectangle(width=self.p(b)[0] - self.p(a)[0], height=0.18, stroke_width=0,
                         fill_color=self.color, fill_opacity=0.8).move_to((self.p(a) + self.p(b)) / 2)
        signs = VGroup(self.sign(a, it.fx_prev), self.sign(b, it.fx))
        mid = DashedLine(self.axes.c2p(m, self.y_range[0]), self.axes.c2p(m, self.y_range[1]),
                         color=YELLOW, stroke_width=2)
        if not hasattr(self, "band"):
            self.band = band
            self.play(FadeIn(band), FadeIn(signs), run_time=self.t(0.6))
        else:
            self.play(Transform(self.band, band), FadeIn(signs), run_time=self.t(0.6))
        self.play(Create(mid), run_time=self.t(0.4))
        self.play(FadeOut(mid), FadeOut(signs), run_time=self.t(0.3))
        return True

    def too_small(self, a: float, b: float) -> bool:
        return False  # the band still shrinks visibly when the midpoint barely moves

    def show_start(self) -> None:
        """No bracket: show the sign of f at both ends."""
        a, b = self.problem.x_prev, self.problem.x0
        parts = []
        for x in (a, b):
            if self.in_view(x):
                try:
                    parts.append(self.sign(x, self.func.f(x)))
                except (ArithmeticError, ValueError):
                    pass
                parts.append(Dot(self.p(x), color=self.color))
        if parts:
            self.play(*[FadeIn(m) for m in parts], run_time=self.t(0.7))


# ----- failure demos: Newton with other inputs --------------------------------------------


class NewtonCycles(NewtonRaphson):
    """f(x) = x³ − 2x + 2 from x0 = 0: the tangents send x back and forth between 0 and 1."""

    problem = Problem("x³ − 2x + 2", x0=0.0)
    title = "Newton fails: cycling"
    subtitle = "x0 = 0 → 1 → 0 → 1 → …"
    note = "Try another x0, or use Secant\n(it finds the real root x ≈ −1.769)."


class NewtonDiverges(NewtonRaphson):
    """f(x) = atan(x) from x0 = 1.5: each tangent overshoots further."""

    problem = Problem("atan(x)", x0=1.5)
    title = "Newton fails: diverging"
    subtitle = "x0 = 1.5: the steps grow instead of shrinking"
    note = "Near-flat tangents throw x far away.\nSecant converges from x(-1) = 1, x0 = 1.5."


class ZeroDerivative(NewtonRaphson):
    """f(x) = x² − 4 at x0 = 0: the tangent is flat and never meets the x axis."""

    problem = Problem("x² − 4", x0=0.0)
    title = "Newton fails: zero derivative"
    subtitle = "x0 = 0: f'(0) = 0"
    note = "A flat tangent never meets the x axis.\nPick any x0 ≠ 0."


# ----- comparison, order and the auto-guess scan ----------------------------------------


class Comparison(ProblemScene):
    """Approximate error (log scale) per iteration for every method, as in the Comparison tab."""

    def construct(self):
        results = self.results()
        series = {r.method: [(it.i, max(math.log10(it.error), -14)) for it in r.iterations
                             if it.error is not None and it.error > 0] for r in results}
        n_max = max([len(r.iterations) for r in results] + [2])
        top = max([y for pts in series.values() for _, y in pts] + [2])
        y_hi = math.ceil(top / 2) * 2 + 1
        x_step = max(1, round(n_max / 10))
        axes = Axes(x_range=[0, n_max + 1, x_step], y_range=[-14, y_hi, 2], x_length=9, y_length=5.2, tips=False,
                    axis_config={"color": GREY_D}).to_corner(DOWN + LEFT, buff=0.9)
        labels = VGroup(
            *[Text(str(v), font_size=16, color=GREY_B).next_to(axes.c2p(v, -14), DOWN, buff=0.1)
              for v in range(x_step, n_max + 2, x_step)],
            *[Text(f"1e{v}", font_size=16, color=GREY_B).next_to(axes.c2p(0, v), LEFT, buff=0.1)
              for v in range(-14, y_hi + 1, 4)],
            Text("iteration", font_size=18, color=GREY_B).next_to(axes, DOWN, buff=0.4),
            Text("error %", font_size=18, color=GREY_B).rotate(math.pi / 2).next_to(axes, LEFT, buff=0.6),
        )
        self.play(FadeIn(self.heading("Comparison: error per iteration")), Create(axes), FadeIn(labels),
                  run_time=self.t(1))
        legend = VGroup()
        for r in results:
            color = METHOD_COLORS[r.method]
            pts = [axes.c2p(i, y) for i, y in series[r.method]]
            line = VGroup(*[Line(a, b, color=color, stroke_width=4) for a, b in zip(pts, pts[1:])])
            dots = VGroup(*[Dot(p, color=color, radius=0.05) for p in pts])
            status = f"{len(r.iterations)} it." if r.converged else "failed"
            entry = Text(f"{r.method}: {status}", font_size=20, color=color)
            entry.next_to(legend, DOWN, aligned_edge=LEFT) if legend else entry.move_to(RIGHT * 4.5 + UP * 2)
            legend.add(entry)
            self.play(Create(line), FadeIn(dots), FadeIn(entry), run_time=self.t(1.6))
        self.wait(self.t(2))


class ConvergenceOrder(ProblemScene):
    """Correct digits per iteration: Newton roughly doubles them, Secant multiplies by 1.618."""

    def construct(self):
        results = self.results()
        head = self.heading("Convergence order: correct digits per step")
        self.play(FadeIn(head), run_time=self.t(1))
        converged = [r for r in results if r.converged]
        if not converged:
            self.play(Write(Text("No method converged, so there is no root to measure against.",
                                 font_size=24, color=RED)))
            self.wait(self.t(2))
            return
        # The most accurate reference: Newton's root when it converged, else the first that did.
        root = next((r.root for r in converged if r.method == "Newton-Raphson"), converged[0].root)
        rows = VGroup()
        for r in results:
            color = METHOD_COLORS[r.method]
            digits = [min(-math.log10(abs(it.x_next - root)), 15) if it.x_next != root else 15
                      for it in r.iterations[:8] if math.isfinite(it.x_next)]
            order = convergence_order(r)
            label = f"{r.method}\np ≈ {order:.2f}" if order is not None else f"{r.method}\n{'—' if r.converged else 'failed'}"
            name = Text(label, font_size=20, color=color)
            bars = VGroup(*[Rectangle(width=0.55, height=max(d, 0.05) * 0.075, stroke_width=0, fill_color=color,
                                      fill_opacity=0.85) for d in digits]) if digits else VGroup(Dot(color=color))
            bars.arrange(RIGHT, buff=0.12, aligned_edge=DOWN)
            nums = VGroup(*[Text(f"{max(d, 0):.0f}", font_size=12).next_to(bar, UP, buff=0.05)
                            for d, bar in zip(digits, bars)])
            name.next_to(bars, LEFT, buff=0.5)
            rows.add(VGroup(name, VGroup(bars, nums)))
        rows.arrange(DOWN, buff=0.3, aligned_edge=LEFT).next_to(head, DOWN, buff=0.35)
        rows.to_edge(LEFT, buff=0.6)
        for row in rows:
            name, (bars, nums) = row
            self.play(FadeIn(name), *[FadeIn(b, shift=UP * 0.2) for b in bars], FadeIn(nums), run_time=self.t(1.2))
        note = Text("bar height = correct decimal digits of x after each iteration (first 8 steps)",
                    font_size=18, color=GREY_B).to_edge(DOWN, buff=0.15)
        self.play(FadeIn(note), run_time=self.t(0.5))
        self.wait(self.t(2))


class AutoGuess(RootScene):
    """The 'Suggest guesses' scan: sample f across an interval and flag every sign change."""

    problem = Problem("sin x − x/5")

    def construct(self):
        self.func = self.problem.parsed()
        lo, hi = self.problem.scan
        self.x_range = snap_range(lo, hi)
        self.y_range = fit_y(self.func, self.x_range)
        self.build("Auto-guess: scanning for sign changes", f"Scan {lo:g} to {hi:g}, 400 samples")
        brackets = find_sign_changes(self.func, lo, hi)
        sweep = ValueTracker(lo)
        cursor = always_redraw(lambda: Line(self.axes.c2p(sweep.get_value(), self.y_range[0]),
                                            self.axes.c2p(sweep.get_value(), self.y_range[1]),
                                            color=YELLOW, stroke_width=2))
        self.add(cursor)
        green = METHOD_COLORS["Secant"]
        last, shown = lo, 0
        per_unit = 6.0 / (hi - lo)  # a full sweep takes about 6 s
        for a, b in brackets:
            self.play(sweep.animate.set_value(b), run_time=self.t(max(per_unit * (b - last), 0.2)))
            mark = Rectangle(width=max(self.p(b)[0] - self.p(a)[0], 0.12), height=0.35, stroke_width=0,
                             fill_color=green, fill_opacity=0.9).move_to(self.p((a + b) / 2))
            parts = [mark]
            if shown < 8:
                parts.append(Text(f"{shown + 1}.  [{a:.3f}, {b:.3f}]", font=MONO, font_size=20, color=green)
                             .move_to(RIGHT * 4.2 + UP * (2.0 - 0.45 * shown)))
            shown += 1
            self.play(*[FadeIn(m, scale=1.3) for m in parts], run_time=self.t(0.5))
            last = b
        self.play(sweep.animate.set_value(hi), run_time=self.t(max(per_unit * (hi - last), 0.2)))
        self.remove(cursor)
        if brackets:
            text = f"{len(brackets)} sign change{'s' if len(brackets) != 1 else ''}.\nThe first one fills x(-1) and x0."
        else:
            text = f"No sign change in [{lo:g}, {hi:g}].\nTry a wider interval."
        self.play(Write(Text(text, font_size=22, color=green if brackets else RED).move_to(RIGHT * 4.2 + DOWN * 2.2)),
                  run_time=self.t(1))
        self.wait(self.t(2))


SCENES = [NewtonRaphson, Secant, ModifiedSecant, Bisection, NewtonCycles, NewtonDiverges, ZeroDerivative,
          Comparison, ConvergenceOrder, AutoGuess]
