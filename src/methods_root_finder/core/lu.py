"""LU decomposition (Doolittle form, found by Gauss elimination) and solving A x = b with it.

A = L U, where U is the upper triangular matrix that Gauss elimination leaves behind and
L is lower triangular with 1s on its diagonal and the elimination multipliers below it.
Then A x = b is solved in two easy steps:
    1. forward substitution:  L y = b   (top to bottom)
    2. back substitution:     U x = y   (bottom to top)

No row swaps (pivoting), as in the course: a zero pivot stops with a message.
"""

from __future__ import annotations

from dataclasses import dataclass

from .linear_systems import check_system


@dataclass
class EliminationStep:
    row: int  # the row that changes (0-based)
    pivot_row: int  # the row subtracted from it
    multiplier: float  # m = U[row][pivot] / U[pivot][pivot], also stored in L[row][pivot]
    after: list[list[float]]  # U after this step


@dataclass
class LUResult:
    lower: list[list[float]]  # L
    upper: list[list[float]]  # U
    steps: list[EliminationStep]
    y: list[float]  # solution of L y = b
    x: list[float]  # solution of U x = y, so of A x = b


def lu_decompose(a: list[list[float]]) -> tuple[list[list[float]], list[list[float]], list[EliminationStep]]:
    """Split A into L and U by Gauss elimination, keeping each multiplier in L."""
    n = len(a)
    upper = [[float(v) for v in row] for row in a]  # start from a copy of A
    lower = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]  # start from the identity
    steps = []
    for k in range(n - 1):  # pivot column k
        if upper[k][k] == 0:
            raise ValueError(f"Zero pivot in row {k + 1}: LU without row swaps cannot continue. "
                             "Reorder the equations.")
        for i in range(k + 1, n):  # every row below the pivot
            m = upper[i][k] / upper[k][k]
            lower[i][k] = m
            for j in range(k, n):  # row i = row i - m * row k
                upper[i][j] -= m * upper[k][j]
            upper[i][k] = 0.0  # exactly zero, not a rounding leftover
            steps.append(EliminationStep(i, k, m, [row[:] for row in upper]))
    if upper[n - 1][n - 1] == 0:
        raise ValueError(f"Zero pivot in row {n}: the matrix is singular, so A x = b has no unique solution.")
    return lower, upper, steps


def forward_substitution(lower: list[list[float]], b: list[float]) -> list[float]:
    """Solve L y = b from the top: y_i = (b_i - sum over j < i of l_ij y_j) / l_ii."""
    n = len(b)
    y = [0.0] * n
    for i in range(n):
        total = b[i]
        for j in range(i):
            total -= lower[i][j] * y[j]
        y[i] = total / lower[i][i]
    return y


def back_substitution(upper: list[list[float]], y: list[float]) -> list[float]:
    """Solve U x = y from the bottom: x_i = (y_i - sum over j > i of u_ij x_j) / u_ii."""
    n = len(y)
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        total = y[i]
        for j in range(i + 1, n):
            total -= upper[i][j] * x[j]
        x[i] = total / upper[i][i]
    return x


def lu_solve(a: list[list[float]], b: list[float]) -> LUResult:
    """Solve A x = b: decompose A = L U, then L y = b, then U x = y."""
    check_system(a, b)
    lower, upper, steps = lu_decompose(a)
    y = forward_substitution(lower, [float(v) for v in b])
    x = back_substitution(upper, y)
    return LUResult(lower, upper, steps, y, x)
