"""What to animate (the same inputs as the app) and how to frame it. No Manim import here.

``Problem`` holds f(x) and the method parameters; ``solve`` runs the app's solver;
``fit_view`` picks axis ranges that show the starting values, the root and the
steps, without letting one runaway iterate shrink everything else to a dot.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np

from methods_root_finder.core._common import DEFAULT_MAX_ITER, DEFAULT_TOL
from methods_root_finder.core.bisection import bisection
from methods_root_finder.core.modified_secant import DEFAULT_DELTA, modified_secant
from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import ParsedFunction, parse_function
from methods_root_finder.core.result import Result
from methods_root_finder.core.secant import secant

METHODS = ("newton", "secant", "modsecant", "bisection")
NEEDS_X_PREV = {"secant", "bisection"}

Range = tuple[float, float, float]  # (start, end, tick step)
MIN_SPAN = 2.0  # narrowest x range shown


@dataclass(frozen=True)
class Problem:
    """f(x) and the solver settings, named as in the app's input panel."""

    function: str = "x³ − 2x − 5"
    x0: float = 3.5  # x0 for the open methods, b for Bisection
    x_prev: float = 1.0  # x(-1) for Secant, a for Bisection
    delta: float = DEFAULT_DELTA  # Modified Secant
    tol: float = DEFAULT_TOL  # % approximate relative error
    max_iter: int = DEFAULT_MAX_ITER
    scan: tuple[float, float] = (-10.0, 10.0)  # interval for the auto-guess scan
    derivative: str | None = None  # f'(x) typed by the user; None: derived automatically

    def parsed(self) -> ParsedFunction:
        return parse_function(self.function, derivative=self.derivative)

    @property
    def display(self) -> str:
        """The right-hand side of "f(x) = …" for titles, as the user typed it.

        "y = x² − 2" shows as "x² − 2", and an equation "cos x = x" as "cos x − (x)".
        """
        text = re.sub(r"^\s*(?:f\s*\(\s*x\s*\)|y)\s*=", "", self.function).strip()
        if text.count("=") == 1:
            lhs, rhs = (part.strip() for part in text.split("="))
            if lhs and rhs:
                return f"{lhs} − ({rhs})"
        return text


def solve(problem: Problem, method: str, func: ParsedFunction | None = None) -> Result:
    """Run one of the app's solvers on the problem."""
    f = func or problem.parsed()
    common = {"tol": problem.tol, "max_iter": problem.max_iter}
    if method == "newton":
        return newton(f, problem.x0, **common)
    if method == "secant":
        return secant(f, problem.x_prev, problem.x0, **common)
    if method == "modsecant":
        return modified_secant(f, problem.x0, delta=problem.delta, **common)
    if method == "bisection":
        return bisection(f, problem.x_prev, problem.x0, **common)
    raise ValueError(f"unknown method {method!r}; choose from {', '.join(METHODS)}")


def nice_step(span: float, target_ticks: int = 6) -> float:
    """A 1-2-5 tick step giving about ``target_ticks`` ticks across ``span``."""
    raw = max(span, 1e-12) / target_ticks
    magnitude = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * magnitude:
            return m * magnitude
    return 10 * magnitude


def snap_range(lo: float, hi: float) -> Range:
    step = nice_step(hi - lo)
    return (math.floor(lo / step) * step, math.ceil(hi / step) * step, step)


def fit_x(result: Result, starts: list[float], max_growth: float = 6.0) -> Range:
    """x range around the starting values and root, plus the steps that stay close.

    Iterates are added in order until one would stretch the range more than
    ``max_growth`` times: from there on the method is running away, and the scene
    shows an arrow to the off-screen value instead.
    """
    core = [x for x in starts if math.isfinite(x)]
    if result.converged and result.root is not None:
        core.append(result.root)
    lo, hi = min(core), max(core)
    base = max(hi - lo, 1.0)
    for it in result.iterations:
        x = it.x_next
        if not math.isfinite(x):
            break
        new_lo, new_hi = min(lo, x), max(hi, x)
        if new_hi - new_lo > max_growth * base:
            break
        lo, hi = new_lo, new_hi
    if hi - lo < MIN_SPAN:  # x0 right next to the root: widen so the curve's shape shows
        mid = (lo + hi) / 2
        lo, hi = mid - MIN_SPAN / 2, mid + MIN_SPAN / 2
    pad = 0.15 * (hi - lo)
    return snap_range(lo - pad, hi + pad)


def fit_y(func: ParsedFunction, x_range: Range, samples: int = 400) -> Range:
    """y range covering f on the x range, ignoring poles (2nd–98th percentile) and including 0."""
    xs = np.linspace(x_range[0], x_range[1], samples)
    ys = func.f_vec(xs)
    ys = ys[np.isfinite(ys)]
    if ys.size == 0:
        return (-1.0, 1.0, 0.5)
    lo, hi = np.percentile(ys, [2, 98])
    lo, hi = min(float(lo), 0.0), max(float(hi), 0.0)
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1
    pad = 0.1 * (hi - lo)
    return snap_range(lo - pad, hi + pad)


def fit_view(problem: Problem, method: str, result: Result,
             func: ParsedFunction | None = None) -> tuple[Range, Range]:
    f = func or problem.parsed()
    starts = [problem.x0] + ([problem.x_prev] if method in NEEDS_X_PREV else [])
    x_range = fit_x(result, starts)
    return x_range, fit_y(f, x_range)
