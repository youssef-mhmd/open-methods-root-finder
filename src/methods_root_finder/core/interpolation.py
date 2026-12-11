"""Interpolation: Newton's divided difference method and the Lagrange method.

Both build the one polynomial of degree n - 1 that passes through n points (x_i, y_i),
so they give the same value at any x. They only write it in different forms:

    Newton:   P(x) = b0 + b1 (x - x0) + b2 (x - x0)(x - x1) + ...
    Lagrange: P(x) = y0 L0(x) + y1 L1(x) + ...      where Li(x) = product over j != i of (x - xj) / (xi - xj)

Plain Python lists only, so every step can be followed by hand.
"""

from __future__ import annotations

from dataclasses import dataclass


def check_points(xs: list[float], ys: list[float]) -> None:
    """Raise ValueError with a readable message if the points cannot be interpolated."""
    if len(xs) != len(ys):
        raise ValueError("Give the same number of x and y values.")
    if len(xs) < 2:
        raise ValueError("Give at least two points.")
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i] == xs[j]:
                raise ValueError(f"The x values must all be different (x = {xs[i]:g} appears twice).")


# ----- Newton's divided differences ---------------------------------------------------

@dataclass
class NewtonResult:
    x: float  # where the polynomial was evaluated
    value: float  # P(x)
    table: list[list[float]]  # table[i][j] = f[x_i, ..., x_(i+j)], the divided difference table
    coefficients: list[float]  # b0, b1, ...: the top row of the table
    terms: list[float]  # b_k (x - x0)...(x - x_(k-1)) for each k; they add up to value


def divided_difference_table(xs: list[float], ys: list[float]) -> list[list[float]]:
    """The divided difference table, one row per point.

    Column 0 holds the y values. Each later column j uses two entries of column j - 1:
        f[x_i, ..., x_(i+j)] = (f[x_(i+1), ..., x_(i+j)] - f[x_i, ..., x_(i+j-1)]) / (x_(i+j) - x_i)
    Row i therefore has n - i entries.
    """
    check_points(xs, ys)
    n = len(xs)
    table = [[float(y)] for y in ys]  # column 0: f[x_i] = y_i
    for j in range(1, n):  # column j
        for i in range(n - j):  # rows that still have an entry in this column
            numerator = table[i + 1][j - 1] - table[i][j - 1]
            denominator = xs[i + j] - xs[i]
            table[i].append(numerator / denominator)
    return table


def newton_value(xs: list[float], coefficients: list[float], x: float) -> tuple[float, list[float]]:
    """Evaluate P(x) = b0 + b1 (x - x0) + b2 (x - x0)(x - x1) + ... term by term."""
    terms = []
    product = 1.0  # (x - x0)(x - x1)...(x - x_(k-1)); empty product for k = 0
    for k, b in enumerate(coefficients):
        terms.append(b * product)
        product *= x - xs[k]
    return sum(terms), terms


def newton_interpolate(xs: list[float], ys: list[float], x: float) -> NewtonResult:
    """Newton's divided difference interpolation of the points, evaluated at x."""
    table = divided_difference_table(xs, ys)
    coefficients = [table[0][k] for k in range(len(xs))]  # the top row: f[x0], f[x0,x1], ...
    value, terms = newton_value(xs, coefficients, x)
    return NewtonResult(x, value, table, coefficients, terms)


# ----- Lagrange -----------------------------------------------------------------------

@dataclass
class LagrangeResult:
    x: float  # where the polynomial was evaluated
    value: float  # P(x)
    basis: list[float]  # L_i(x) for each point
    terms: list[float]  # y_i * L_i(x); they add up to value


def lagrange_basis(xs: list[float], i: int, x: float) -> float:
    """L_i(x) = product over j != i of (x - x_j) / (x_i - x_j). It is 1 at x_i and 0 at every other x_j."""
    result = 1.0
    for j in range(len(xs)):
        if j != i:
            result *= (x - xs[j]) / (xs[i] - xs[j])
    return result


def lagrange_interpolate(xs: list[float], ys: list[float], x: float) -> LagrangeResult:
    """Lagrange interpolation of the points, evaluated at x."""
    check_points(xs, ys)
    basis = [lagrange_basis(xs, i, x) for i in range(len(xs))]
    terms = [ys[i] * basis[i] for i in range(len(xs))]
    return LagrangeResult(x, sum(terms), basis, terms)
