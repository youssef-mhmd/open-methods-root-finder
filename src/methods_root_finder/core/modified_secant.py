"""Modified Secant (PRD bonus 4): x(i+1) = x(i) - d*x(i)*f(x(i)) / (f(x(i) + d*x(i)) - f(x(i)))."""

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

METHOD = "Modified Secant"
DEFAULT_DELTA = 0.01


def modified_secant(
    func: ParsedFunction,
    x0: float,
    delta: float = DEFAULT_DELTA,
    tol: float = DEFAULT_TOL,
    max_iter: int = DEFAULT_MAX_ITER,
    f_tol: float = DEFAULT_F_TOL,
) -> Result:
    """Secant with one starting value: the second point is x(i) perturbed by the fraction delta.

    Iteration.dfx holds the slope estimate (f(x + d*x) - f(x)) / (d*x), so the
    table reads like Newton's with an approximate derivative.
    """
    validate(tol, max_iter, f_tol)
    if not delta > 0:
        raise ValueError("The perturbation fraction δ must be positive.")
    start = time.perf_counter()
    result = Result(method=METHOD, root=None)
    x = float(x0)
    try:
        fx = evaluate(func.f, x)
        for i in range(max_iter):
            h = delta * x
            if h == 0:
                raise SolverFailure(f"Perturbation is zero at x = {x:g}. Use a non-zero initial guess.")
            f_shift = evaluate(func.f, x + h)
            if f_shift == fx:
                raise SolverFailure("Division by zero: f values are equal. Change the initial guess or δ.")
            x_next = x - h * fx / (f_shift - fx)
            check_finite(x_next)
            error = relative_error(x_next, x)
            result.iterations.append(Iteration(i, None, x, fx, (f_shift - fx) / h, x_next, error))
            fx_next = evaluate(func.f, x_next)
            if (error is not None and error <= tol) or abs(fx_next) < f_tol:
                result.root, result.converged = x_next, True
                result.message = converged_message(i + 1)
                break
            x, fx = x_next, fx_next
        else:
            result.message = max_iter_message(max_iter)
    except SolverFailure as failure:
        result.message = failure.message
    result.elapsed_ms = (time.perf_counter() - start) * 1000
    return result
