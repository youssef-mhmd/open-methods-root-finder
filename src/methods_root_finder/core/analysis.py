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


# Function evaluations each method needs per iteration (the usual textbook cost).
# Newton needs f and f'; Secant reuses f(x(i-1)) so it needs one new f; Modified Secant
# needs f(x) and f(x + δx); Bisection needs f at the midpoint.
EVALS_PER_ITERATION = {"Newton-Raphson": 2, "Secant": 1, "Modified Secant": 2, "Bisection": 1}
EXPECTED_ORDER = {"Newton-Raphson": "2 (quadratic)", "Secant": "1.618 (superlinear)",
                  "Modified Secant": "1 (linear, but with a small factor when δ is small)", "Bisection": "1 (linear)"}


def evaluations(result: Result) -> int:
    """Function evaluations the run cost: iterations × evaluations per iteration."""
    return len(result.iterations) * EVALS_PER_ITERATION.get(result.method, 1)


def _decimals_agreeing(a: float, b: float) -> int:
    diff = abs(a - b)
    if diff == 0:
        return 15
    return max(0, min(15, int(-math.log10(diff / max(1.0, abs(a))))))


def discuss(results: list[Result]) -> list[tuple[str, str]]:
    """A plain-language comparison of the results: (heading, paragraph) pairs.

    Covers accuracy, number of iterations, computational efficiency and convergence,
    as the project brief asks. Empty when there is nothing to compare.
    """
    if not results:
        return []
    ok = [r for r in results if r.converged and r.root is not None]
    failed = [r for r in results if not r.converged]
    sections: list[tuple[str, str]] = []

    # Accuracy
    lines = []
    for r in ok:
        err = r.iterations[-1].error if r.iterations else None
        err_text = "an undefined final error (the root is 0)" if err is None else f"a final approximate error of {err:.2e} %"
        lines.append(f"{r.method} found x = {r.root:.10g} with {err_text}.")
    if len(ok) >= 2:
        worst = min(_decimals_agreeing(ok[0].root, r.root) for r in ok[1:])
        lines.append(f"The roots agree to about {worst} decimal places, so the methods confirm each other.")
    for r in failed:
        lines.append(f"{r.method} did not give a root: {r.message}")
    sections.append(("Accuracy", " ".join(lines)))

    # Iterations
    if len(ok) >= 2:
        ranked = sorted(ok, key=lambda r: len(r.iterations))
        order = ", ".join(f"{r.method} {len(r.iterations)}" for r in ranked)
        text = f"Needed: {order}. {ranked[0].method} needed the fewest."
    elif ok:
        text = f"{ok[0].method} needed {len(ok[0].iterations)} iterations."
    else:
        text = "No method converged, so the iteration counts cannot be compared."
    sections.append(("Iterations", text))

    # Efficiency
    if ok:
        parts = [f"{r.method} {evaluations(r)} ({EVALS_PER_ITERATION.get(r.method, 1)} per iteration)" for r in ok]
        cheapest = min(ok, key=evaluations)
        text = (f"Function evaluations: {', '.join(parts)}. {cheapest.method} did the least work. "
                "Newton needs f(x) and f'(x) each step, while Secant needs only one new f(x) and no derivative, "
                "so Secant can be cheaper overall even when it takes more iterations. "
                "Run times (Time column) are well under a millisecond and vary between runs, "
                "so the evaluation count is the fairer measure.")
    else:
        text = "Efficiency cannot be compared because no method converged."
    sections.append(("Efficiency", text))

    # Convergence
    lines = []
    for r in results:
        p = convergence_order(r)
        expected = EXPECTED_ORDER.get(r.method, "?")
        measured = "too few steps to measure" if p is None else f"measured p ≈ {p:.2f}"
        lines.append(f"{r.method}: {measured}, theory {expected}.")
    lines.append("A higher order means the number of correct digits grows faster each step; "
                 "the steeper line in the chart shows this.")
    if failed:
        lines.append("Open methods can fail (bad starting guess, f'(x) = 0, cycling, divergence), "
                     "while Bisection always converges once the root is bracketed.")
    sections.append(("Convergence", " ".join(lines)))
    return sections


def discussion_text(results: list[Result]) -> str:
    return "\n\n".join(f"{heading}: {body}" for heading, body in discuss(results))
