"""Helpers built on top of the solvers: convergence order, starting-value scan, step mode."""

from __future__ import annotations

import math

import numpy as np

from .parser import ParsedFunction
from .result import Result


def convergence_order(result: Result) -> float | None:
    """Estimate p from the last three step sizes e(i) = |x(i+1) - x(i)| (PRD bonus 3).

    p ≈ ln(e(i+1) / e(i)) / ln(e(i) / e(i-1)). Expect about 2 for Newton,
    about 1.618 for Secant and 1 for Bisection. None when there are too few steps.
    """
    # Steps at the level of rounding noise say nothing about the order.
    steps = [
        abs(it.x_next - it.x)
        for it in result.iterations
        if abs(it.x_next - it.x) > 1e-13 * max(1.0, abs(it.x))
    ]
    if result.method == "Bisection":  # its "step" is the change in midpoint
        mids = [it.x_next for it in result.iterations]
        steps = [abs(b - a) for a, b in zip(mids, mids[1:]) if b != a]
    if len(steps) < 3:
        return None
    e0, e1, e2 = steps[-3:]
    denominator = math.log(e1 / e0)
    if denominator == 0:
        return None
    p = math.log(e2 / e1) / denominator
    return p if math.isfinite(p) else None


def find_sign_changes(func: ParsedFunction, a: float, b: float, samples: int = 400) -> list[tuple[float, float]]:
    """Sub-intervals of [a, b] where f changes sign: good starting values (PRD bonus 7).

    Points where f is undefined are skipped, and sign changes across a pole
    (where |f| grows towards the middle, as with tan(x)) are left out.
    """
    lo, hi = sorted((float(a), float(b)))
    xs = np.linspace(lo, hi, samples + 1)
    ys = func.f_vec(xs)
    brackets: list[tuple[float, float]] = []
    for x0, x1, y0, y1 in zip(xs, xs[1:], ys, ys[1:]):
        if not (math.isfinite(y0) and math.isfinite(y1)):
            continue
        if y0 == 0:
            brackets.append((float(x0), float(x1)))
        elif y0 * y1 < 0:
            y_mid = func.f_vec(np.array([(x0 + x1) / 2]))[0]
            if math.isfinite(y_mid) and abs(y_mid) <= max(abs(y0), abs(y1)):
                brackets.append((float(x0), float(x1)))
    if math.isfinite(ys[-1]) and ys[-1] == 0:
        brackets.append((float(xs[-2]), float(xs[-1])))
    return brackets


def truncate(result: Result, steps: int) -> Result:
    """The result as it looks after the first ``steps`` iterations (PRD bonus 1)."""
    if steps >= len(result.iterations):
        return result
    return Result(
        method=result.method,
        root=None,
        iterations=result.iterations[:steps],
        converged=False,
        message=f"Step {steps} of {len(result.iterations)}",
        elapsed_ms=result.elapsed_ms,
    )
