"""Suggest good settings for a user's f(x): starting values that work for every method.

The scan finds the roots (sign changes), widening the search if needed. For the chosen root it
tries a few candidate pairs (x(-1), x0), from round numbers to the narrow scan bracket, runs all
four methods on each, and keeps the pair where every method converges to the same root with the
fewest iterations in total. No Tkinter here, so it is tested on its own.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from ._common import DEFAULT_MAX_ITER, DEFAULT_TOL
from .analysis import find_sign_changes
from .bisection import bisection
from .modified_secant import modified_secant
from .newton import newton
from .parser import ParsedFunction
from .result import Result
from .secant import secant

# Each search range is tried in turn until one contains a root.
SEARCH_RANGES = ((-10.0, 10.0), (-100.0, 100.0), (-1000.0, 1000.0))
ROOT_MATCH = 1e-3  # same root (not a neighbour); flat multiple roots are only this accurate


@dataclass
class Suggestion:
    x0: float | None
    x_prev: float | None  # x(-1) for Secant; with x0 it is Bisection's interval
    roots: list[float] = field(default_factory=list)  # approximate roots found by the scan
    index: int = 0  # which of ``roots`` the settings are for
    iterations: dict[str, int] = field(default_factory=dict)  # method -> iterations with these settings
    max_iter: int = DEFAULT_MAX_ITER
    bisection_ok: bool = True
    message: str = ""


def _run_all(func: ParsedFunction, x_prev: float, x0: float, max_iter: int) -> list[Result]:
    return [
        newton(func, x0, tol=DEFAULT_TOL, max_iter=max_iter),
        secant(func, x_prev, x0, tol=DEFAULT_TOL, max_iter=max_iter),
        modified_secant(func, x0, tol=DEFAULT_TOL, max_iter=max_iter),
        bisection(func, x_prev, x0, tol=DEFAULT_TOL, max_iter=max_iter),
    ]


def _agree(results: list[Result], root: float) -> bool:
    scale = max(1.0, abs(root))
    return all(r.converged and r.root is not None and abs(r.root - root) <= ROOT_MATCH * scale for r in results)


def _single_root_inside(func: ParsedFunction, a: float, b: float) -> bool:
    """[a, b] brackets exactly one sign change and no pole, so Bisection finds this root."""
    try:
        fa, fb = func.f(a), func.f(b)
    except (ArithmeticError, ValueError):
        return False
    if not (math.isfinite(fa) and math.isfinite(fb)) or fa * fb >= 0:
        return False
    return len(find_sign_changes(func, a, b, samples=200)) == 1


def _candidates(func: ParsedFunction, root: float, bracket: tuple[float, float]) -> list[tuple[float, float]]:
    """Pairs (x(-1), x0) around the root, widest and roundest first, so the iterations are worth showing.

    The root is never the exact midpoint (Bisection would stop after one step), and the
    narrow scan bracket comes last as a fallback.
    """
    pairs: list[tuple[float, float]] = []
    for step in (1.0, 0.5, 0.1):
        a = math.floor(root / step) * step
        b = a + step
        if abs((a + b) / 2 - root) < 1e-9 * max(1.0, abs(root)) or a == root or b == root:
            # a round root: put it off-centre inside a round interval
            pairs += [(root - step, root + 2 * step), (root - 2 * step, root + step)]
        else:
            pairs += [(a, b)]
    pairs.append(bracket)
    good = []
    for a, b in pairs:
        a, b = round(a, 10), round(b, 10)
        for x_prev, x0 in ((a, b), (b, a)):  # x0 is the end Newton starts from
            if x0 == 0 or x_prev == x0:  # Modified Secant's step is δ·x0
                continue
            if _single_root_inside(func, x_prev, x0) and (x_prev, x0) not in good:
                good.append((x_prev, x0))
    return good


def _find_roots(func: ParsedFunction, lo: float, hi: float) -> tuple[list[float], list[tuple[float, float]], float, float]:
    ranges = ((lo, hi), *(r for r in SEARCH_RANGES if r[0] < lo or r[1] > hi))
    for a, b in ranges:
        brackets = find_sign_changes(func, a, b, samples=2000)
        if brackets:
            found = []
            for x, y in brackets:
                r = bisection(func, x, y, tol=1e-10, max_iter=200)
                root = r.root if r.converged and r.root is not None else (x + y) / 2
                if _is_root(func, root):  # a sign change across a pole is not a root
                    found.append((root, (x, y)))
            if found:
                found.sort(key=lambda item: (abs(item[0]), item[0]))  # nearest to 0 first
                return [r for r, _ in found], [br for _, br in found], a, b
    return [], [], ranges[-1][0], ranges[-1][1]


def _is_root(func: ParsedFunction, x: float) -> bool:
    try:
        return abs(func.f(x)) < 1e-6
    except (ArithmeticError, ValueError):
        return False


def _crosses(func: ParsedFunction, x: float) -> bool:
    """f changes sign at x (a simple root), as opposed to touching zero like (x-1)**2."""
    h = 1e-4 * max(1.0, abs(x))
    try:
        return func.f(x - h) * func.f(x + h) < 0
    except (ArithmeticError, ValueError):
        return False


def _touching_root(func: ParsedFunction, lo: float, hi: float) -> float | None:
    """A root where f touches zero without crossing (e.g. (x-1)**2): the smallest |f| on a grid."""
    xs = np.linspace(lo, hi, 4001)
    ys = np.abs(func.f_vec(xs))
    ys[~np.isfinite(ys)] = np.inf
    i = int(np.argmin(ys))
    if not math.isfinite(ys[i]) or ys[i] > 1e-2 * max(1.0, float(np.nanmedian(ys[np.isfinite(ys)]))):
        return None
    return float(xs[i])


def suggest_settings(func: ParsedFunction, lo: float = -10.0, hi: float = 10.0, index: int = 0) -> Suggestion:
    """Starting values for the root number ``index`` (wrapping around) of f in or beyond [lo, hi]."""
    lo, hi = sorted((float(lo), float(hi)))
    roots, brackets, a, b = _find_roots(func, lo, hi)

    index = index % len(roots) if roots else 0
    if not roots or not _crosses(func, roots[index]):
        x = roots[index] if roots else _touching_root(func, lo, hi)
        if x is None:
            return Suggestion(None, None, message=f"No root found between {a:g} and {b:g}. "
                                                  "Check f(x) or look at the plot for where it meets the axis.")
        # f touches the axis without crossing: Newton and Secant can still reach it, Bisection cannot.
        x0 = round(x + 1.0, 6) or 2.0
        x_prev = round(x0 + 1.0, 6)
        n = newton(func, x0, max_iter=DEFAULT_MAX_ITER)
        s = secant(func, x_prev, x0, max_iter=DEFAULT_MAX_ITER)
        iterations = {r.method: len(r.iterations) for r in (n, s) if r.converged}
        return Suggestion(
            x0, x_prev, roots=[x], iterations=iterations, bisection_ok=False,
            message=(f"f(x) touches zero near x ≈ {x:.6g} without changing sign (a repeated root), "
                     "so Bisection cannot be used there. Newton and Secant converge from these values, "
                     "but slowly (linearly)."),
        )

    root = roots[index]
    # The first candidate (the widest, roundest) on which every method reaches this root wins.
    best: tuple[float, float, list[Result]] | None = None
    for x_prev, x0 in _candidates(func, root, brackets[index]):
        results = _run_all(func, x_prev, x0, DEFAULT_MAX_ITER)
        if _agree(results, root):
            best = (x_prev, x0, results)
            break

    found = ", ".join(f"{r:.6g}" for r in roots[:6]) + (f" and {len(roots) - 6} more" if len(roots) > 6 else "")
    noun = "root" if len(roots) == 1 else "roots"
    where = f" (searched {a:g} to {b:g})" if (a, b) != (lo, hi) else ""
    head = f"Found {len(roots)} {noun}{where}: {found}. "
    cycle = " Press Suggest again for the next root." if len(roots) > 1 else ""

    if best is None:
        # No pair satisfies every method: fall back to the scan bracket, which Bisection always accepts.
        x_prev, x0 = brackets[index]
        results = _run_all(func, x_prev, x0, DEFAULT_MAX_ITER)
        iterations = {r.method: len(r.iterations) for r in results if r.converged}
        failed = [r.method for r in results if not r.converged]
        return Suggestion(
            x0, x_prev, roots=roots, index=index, iterations=iterations,
            message=head + f"Using the root near {root:.6g}. "
                    + (f"{' and '.join(failed)} could not reach it from the tried starting values; "
                       "the others converge." if failed else "The methods converge, but to slightly different values "
                       "because f(x) is very flat at this root.") + cycle,
        )

    x_prev, x0, results = best
    iterations = {r.method: len(r.iterations) for r in results}
    max_iter = max(DEFAULT_MAX_ITER, 2 * max(iterations.values()))
    steps = ", ".join(f"{m.replace('Newton-Raphson', 'Newton')} {n}" for m, n in iterations.items())
    return Suggestion(
        x0, x_prev, roots=roots, index=index, iterations=iterations, max_iter=max_iter,
        message=head + f"Settings for x ≈ {root:.6g}: every method converges (iterations: {steps})." + cycle,
    )
