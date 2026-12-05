"""Stopping rules and failure messages shared by Newton-Raphson and Secant (PRD 5.3, 5.4)."""

from __future__ import annotations

import math
from collections.abc import Callable

DEFAULT_TOL = 0.0001  # % approximate relative error
DEFAULT_MAX_ITER = 500  # cheap, and enough for slow cases (repeated roots, far starting values)
DEFAULT_F_TOL = 1e-12  # stop when |f(x)| falls below this

# Iterates beyond this size are treated as running off to infinity.
DIVERGENCE_LIMIT = 1e100

MSG_DIVERGING = "Method is diverging."


class SolverFailure(Exception):
    """Internal signal: stop iterating and report ``message`` in the Result."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def undefined_message(x: float) -> str:
    return f"f(x) is undefined at x = {x:g}."


def max_iter_message(n: int) -> str:
    return f"Did not converge in {n} iterations."


def converged_message(n: int) -> str:
    return f"Converged in {n} iteration{'s' if n != 1 else ''}."


def validate(tol: float, max_iter: int, f_tol: float) -> None:
    if not tol >= 0:
        raise ValueError("Tolerance must be zero or positive.")
    if max_iter < 1:
        raise ValueError("Max iterations must be at least 1.")
    if not f_tol >= 0:
        raise ValueError("The |f(x)| threshold must be zero or positive.")


def relative_error(x_new: float, x_old: float) -> float | None:
    """Approximate relative error in %, or None when x_new is 0 (undefined)."""
    if x_new == 0:
        return None
    return abs((x_new - x_old) / x_new) * 100


def check_finite(x: float) -> None:
    if not math.isfinite(x) or abs(x) > DIVERGENCE_LIMIT:
        raise SolverFailure(MSG_DIVERGING)


def evaluate(func: Callable[[float], float], x: float) -> float:
    """Evaluate func, turning numeric trouble into SolverFailure messages."""
    from .parser import UndefinedError  # local import keeps this module dependency-free

    try:
        value = func(x)
    except UndefinedError:
        raise SolverFailure(undefined_message(x)) from None
    except OverflowError:
        raise SolverFailure(MSG_DIVERGING) from None
    if not math.isfinite(value):
        raise SolverFailure(MSG_DIVERGING)
    return value
