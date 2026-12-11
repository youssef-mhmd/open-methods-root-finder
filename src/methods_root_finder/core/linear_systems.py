"""Iterative methods for A x = b: the Jacobi method and the Gauss-Seidel method.

Equation i is solved for x_i:
    x_i = (b_i - sum over j != i of a_ij x_j) / a_ii

Jacobi uses only the values from the previous iteration on the right-hand side.
Gauss-Seidel uses each new x_j as soon as it is computed, so it usually needs fewer iterations.
Both are sure to converge when A is strictly diagonally dominant (|a_ii| > sum of the other |a_ij| in each row).

The stopping rule is the same as for the root-finding methods: every unknown's approximate
relative error |(x_new - x_old) / x_new| x 100 is at most the tolerance in %.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

DEFAULT_TOL = 0.0001  # %
DEFAULT_MAX_ITER = 100
DIVERGENCE_LIMIT = 1e100
NOT_DOMINANT_TIP = "A is not diagonally dominant, so the method may not converge. Try reordering the equations."


@dataclass
class Step:
    k: int  # iteration number, starting at 1
    x: list[float]  # the unknowns after this iteration
    errors: list[float | None]  # approximate relative error of each unknown, in %
    max_error: float | None  # the largest of them: what the stopping rule checks


@dataclass
class IterativeResult:
    method: str
    x: list[float] | None  # the solution, or None when the method failed
    steps: list[Step] = field(default_factory=list)
    converged: bool = False
    message: str = ""
    diagonally_dominant: bool = False


def check_system(a: list[list[float]], b: list[float]) -> None:
    """Raise ValueError with a readable message if A x = b is not a square system."""
    n = len(a)
    if n == 0:
        raise ValueError("Enter the matrix A.")
    for row in a:
        if len(row) != n:
            raise ValueError(f"A must be square: it has {n} rows, so every row needs {n} numbers.")
    if len(b) != n:
        raise ValueError(f"b needs {n} numbers, one per row of A.")


def is_diagonally_dominant(a: list[list[float]]) -> bool:
    """True when |a_ii| > sum of |a_ij| (j != i) in every row."""
    for i, row in enumerate(a):
        others = sum(abs(row[j]) for j in range(len(row)) if j != i)
        if abs(row[i]) <= others:
            return False
    return True


def _relative_error(new: float, old: float) -> float | None:
    """|(new - old) / new| x 100, or None when new is 0 (the error is then undefined)."""
    if new == 0:
        return None if old != 0 else 0.0
    return abs((new - old) / new) * 100


def _iterate(method: str, a, b, x0, tol, max_iter, use_new_values: bool) -> IterativeResult:
    check_system(a, b)
    n = len(a)
    for i in range(n):
        if a[i][i] == 0:
            raise ValueError(f"a{i + 1}{i + 1} is zero, so x{i + 1} cannot be solved from equation {i + 1}. "
                             "Reorder the equations so no diagonal entry is zero.")
    x = [0.0] * n if x0 is None else [float(v) for v in x0]
    if len(x) != n:
        raise ValueError(f"The starting guess needs {n} numbers.")
    if max_iter < 1:
        raise ValueError("Max iterations must be at least 1.")

    result = IterativeResult(method, None, diagonally_dominant=is_diagonally_dominant(a))
    for k in range(1, max_iter + 1):
        x_old = x[:]  # the values from the previous iteration
        x_new = x[:]
        for i in range(n):
            total = b[i]
            for j in range(n):
                if j != i:
                    # Gauss-Seidel takes x_j from this iteration once it exists (j < i); Jacobi never does
                    xj = x_new[j] if use_new_values else x_old[j]
                    total -= a[i][j] * xj
            x_new[i] = total / a[i][i]
        if any(not math.isfinite(v) or abs(v) > DIVERGENCE_LIMIT for v in x_new):
            result.message = "Method is diverging. " + NOT_DOMINANT_TIP
            return result
        errors = [_relative_error(x_new[i], x_old[i]) for i in range(n)]
        known = [e for e in errors if e is not None]
        max_error = max(known) if known else None
        result.steps.append(Step(k, x_new, errors, max_error))
        x = x_new
        if max_error is not None and max_error <= tol:
            result.x, result.converged = x, True
            result.message = f"Converged in {k} iteration{'s' if k != 1 else ''}."
            return result
    result.message = f"Did not converge in {max_iter} iterations."
    if not result.diagonally_dominant:
        result.message += " " + NOT_DOMINANT_TIP
    return result


def jacobi(a: list[list[float]], b: list[float], x0: list[float] | None = None,
           tol: float = DEFAULT_TOL, max_iter: int = DEFAULT_MAX_ITER) -> IterativeResult:
    """Jacobi method: every new x_i is computed from the previous iteration's values only."""
    return _iterate("Jacobi", a, b, x0, tol, max_iter, use_new_values=False)


def gauss_seidel(a: list[list[float]], b: list[float], x0: list[float] | None = None,
                 tol: float = DEFAULT_TOL, max_iter: int = DEFAULT_MAX_ITER) -> IterativeResult:
    """Gauss-Seidel method: each new x_i is used straight away for the next unknowns."""
    return _iterate("Gauss-Seidel", a, b, x0, tol, max_iter, use_new_values=True)
