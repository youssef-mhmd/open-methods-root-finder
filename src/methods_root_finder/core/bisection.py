"""Bisection baseline (PRD bonus 5): a bracketing method, to contrast with the open methods.

Iterations reuse the Secant fields: x_prev = a, x = b, fx_prev = f(a), fx = f(b),
x_next = the midpoint x_r.
"""

from __future__ import annotations

import time

from ._common import (
    DEFAULT_F_TOL,
    DEFAULT_MAX_ITER,
    DEFAULT_TOL,
    SolverFailure,
    converged_message,
    evaluate,
    max_iter_message,
    relative_error,
    validate,
)
from .parser import ParsedFunction
from .result import Iteration, Result

METHOD = "Bisection"
SAME_SIGN_MESSAGE = "f(a) and f(b) must have opposite signs. Choose an interval around the root."


def bisection(
    func: ParsedFunction,
    a: float,
    b: float,
    tol: float = DEFAULT_TOL,
    max_iter: int = DEFAULT_MAX_ITER,
    f_tol: float = DEFAULT_F_TOL,
) -> Result:
    """Halve [a, b] until the midpoint settles. Same stopping rules as the open methods."""
    validate(tol, max_iter, f_tol)
    start = time.perf_counter()
    result = Result(method=METHOD, root=None)
    a, b = sorted((float(a), float(b)))
    try:
        fa, fb = evaluate(func.f, a), evaluate(func.f, b)
        if fa == 0 or fb == 0:  # an endpoint is already the root
            result.root, result.converged = (a if fa == 0 else b), True
            result.message = converged_message(0)
        elif fa * fb > 0:
            raise SolverFailure(SAME_SIGN_MESSAGE)
        else:
            x_old: float | None = None
            for i in range(max_iter):
                xr = (a + b) / 2
                error = relative_error(xr, x_old) if x_old is not None else None
                result.iterations.append(Iteration(i, a, b, fb, None, xr, error, fx_prev=fa))
                fr = evaluate(func.f, xr)
                if (error is not None and error <= tol) or abs(fr) < f_tol:
                    result.root, result.converged = xr, True
                    result.message = converged_message(i + 1)
                    break
                if fa * fr < 0:
                    b, fb = xr, fr
                else:
                    a, fa = xr, fr
                x_old = xr
            else:
                result.message = max_iter_message(max_iter)
    except SolverFailure as failure:
        result.message = failure.message
    result.elapsed_ms = (time.perf_counter() - start) * 1000
    return result
