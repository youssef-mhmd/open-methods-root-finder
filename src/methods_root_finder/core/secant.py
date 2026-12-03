"""Secant: x(i+1) = x(i) - f(x(i)) * (x(i-1) - x(i)) / (f(x(i-1)) - f(x(i)))."""

from __future__ import annotations

import time

from ._common import (
    DEFAULT_F_TOL,
    DEFAULT_MAX_ITER,
    DEFAULT_TOL,
    MSG_DIVERGING,
    SolverFailure,
    check_finite,
    converged_message,
    evaluate,
    max_iter_message,
    relative_error,
    validate,
)
from .parser import ParsedFunction
from .result import Iteration, Result

METHOD = "Secant"
RUNAWAY_FACTOR = 1e6


def secant(
    func: ParsedFunction,
    x_prev: float,
    x0: float,
    tol: float = DEFAULT_TOL,
    max_iter: int = DEFAULT_MAX_ITER,
    f_tol: float = DEFAULT_F_TOL,
) -> Result:
    """Find a root of func.f from the two starting values x(-1) = x_prev and x0.

    Same stopping rules as Newton-Raphson; no derivative is needed.
    """
    validate(tol, max_iter, f_tol)
    start = time.perf_counter()
    result = Result(method=METHOD, root=None)
    x_old, x = float(x_prev), float(x0)
    # Iterates this far beyond the starting values mean the method ran away.
    runaway = RUNAWAY_FACTOR * max(1.0, abs(x_old), abs(x))
    try:
        f_old = evaluate(func.f, x_old)
        fx = evaluate(func.f, x)
        for i in range(max_iter):
            if f_old == fx:
                # Far from the start, equal f values usually mean f has flattened
                # out in floating point (e.g. atan(x) -> pi/2): that is divergence.
                if abs(x) > runaway:
                    raise SolverFailure(MSG_DIVERGING)
                raise SolverFailure("Division by zero: f values are equal. Change the initial guesses.")
            x_next = x - fx * (x_old - x) / (f_old - fx)
            check_finite(x_next)
            error = relative_error(x_next, x)
            result.iterations.append(Iteration(i, x_old, x, fx, None, x_next, error, fx_prev=f_old))
            fx_next = evaluate(func.f, x_next)
            if (error is not None and error <= tol) or abs(fx_next) < f_tol:
                result.root = x_next
                result.converged = True
                result.message = converged_message(i + 1)
                break
            x_old, f_old, x, fx = x, fx, x_next, fx_next
        else:
            result.message = max_iter_message(max_iter)
    except SolverFailure as failure:
        result.message = failure.message
    result.elapsed_ms = (time.perf_counter() - start) * 1000
    return result
