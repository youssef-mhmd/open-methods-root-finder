"""Newton-Raphson: x(i+1) = x(i) - f(x(i)) / f'(x(i))."""

from __future__ import annotations

import time

from ._common import (
    DEFAULT_F_TOL,
    DEFAULT_MAX_ITER,
    DEFAULT_TOL,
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

METHOD = "Newton-Raphson"


def newton(
    func: ParsedFunction,
    x0: float,
    tol: float = DEFAULT_TOL,
    max_iter: int = DEFAULT_MAX_ITER,
    f_tol: float = DEFAULT_F_TOL,
) -> Result:
    """Find a root of func.f starting from x0.

    Stops when the relative error is <= tol (%), when |f(x)| < f_tol, or after
    max_iter iterations. Failures are reported in the Result, not raised.
    """
    validate(tol, max_iter, f_tol)
    start = time.perf_counter()
    result = Result(method=METHOD, root=None)
    x = float(x0)
    try:
        fx = evaluate(func.f, x)
        for i in range(max_iter):
            dfx = evaluate(func.df, x)
            if dfx == 0:
                raise SolverFailure(f"Derivative is zero at x = {x:g}. Try a different initial guess.")
            x_next = x - fx / dfx
            check_finite(x_next)
            error = relative_error(x_next, x)
            result.iterations.append(Iteration(i, None, x, fx, dfx, x_next, error))
            fx_next = evaluate(func.f, x_next)
            if (error is not None and error <= tol) or abs(fx_next) < f_tol:
                result.root = x_next
                result.converged = True
                result.message = converged_message(i + 1)
                break
            x, fx = x_next, fx_next
        else:
            result.message = max_iter_message(max_iter)
    except SolverFailure as failure:
        result.message = failure.message
    result.elapsed_ms = (time.perf_counter() - start) * 1000
    return result
