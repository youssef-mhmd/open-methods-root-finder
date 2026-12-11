"""Curve fitting by least squares: linear and nonlinear models.

Linear:       y = a0 + a1 x
Polynomial:   y = a0 + a1 x + ... + am x^m    (normal equations, solved with LU decomposition)
Exponential:  y = a e^(b x)   ->  ln y = ln a + b x        (a straight-line fit of ln y against x)
Power:        y = a x^b       ->  log y = log a + b log x  (a straight-line fit of log y against log x)

The exponential and power models are linearised: take logs, fit a straight line, then turn the
line's intercept and slope back into a and b. How good the fit is (r^2, standard error) is always
measured on the original y values.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .lu import lu_solve

MODELS = ("linear", "polynomial", "exponential", "power")


@dataclass
class LineFit:
    """A least-squares straight line Y = a0 + a1 X, with the sums that give it."""

    n: int
    sum_x: float
    sum_y: float
    sum_x2: float
    sum_xy: float
    a0: float  # intercept
    a1: float  # slope


@dataclass
class FitResult:
    model: str
    coefficients: dict[str, float]  # e.g. {"a0": ..., "a1": ...} or {"a": ..., "b": ...}
    equation: str
    xs: list[float]
    ys: list[float]
    big_x: list[float]  # the x values the line was fitted to (x, or log x for the power model)
    big_y: list[float]  # the y values the line was fitted to (y, ln y or log y)
    line: LineFit | None  # the straight-line fit behind it (None for a polynomial)
    normal_matrix: list[list[float]] | None  # polynomial only: the normal equations [A | b]
    predicted: list[float]  # the model's y at each x
    st: float  # sum of (y - mean y)^2
    sr: float  # sum of (y - predicted y)^2
    r2: float  # coefficient of determination (St - Sr) / St
    std_error: float | None  # standard error of the estimate sqrt(Sr / (n - number of coefficients))


def _check(xs: list[float], ys: list[float], needed: int) -> None:
    if len(xs) != len(ys):
        raise ValueError("Give the same number of x and y values.")
    if len(xs) < needed:
        raise ValueError(f"This model needs at least {needed} points.")
    if all(x == xs[0] for x in xs):
        raise ValueError("The x values must not all be the same.")


def fit_line(big_x: list[float], big_y: list[float]) -> LineFit:
    """Least-squares line through (X, Y):
        a1 = (n ΣXY - ΣX ΣY) / (n ΣX^2 - (ΣX)^2)
        a0 = mean(Y) - a1 mean(X)
    """
    n = len(big_x)
    sum_x = sum(big_x)
    sum_y = sum(big_y)
    sum_x2 = sum(x * x for x in big_x)
    sum_xy = sum(x * y for x, y in zip(big_x, big_y))
    a1 = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x**2)
    a0 = sum_y / n - a1 * sum_x / n
    return LineFit(n, sum_x, sum_y, sum_x2, sum_xy, a0, a1)


def _quality(ys: list[float], predicted: list[float], n_coefficients: int) -> tuple[float, float, float, float | None]:
    """St, Sr, r^2 and the standard error, all on the original y values."""
    n = len(ys)
    mean = sum(ys) / n
    st = sum((y - mean) ** 2 for y in ys)
    sr = sum((y - p) ** 2 for y, p in zip(ys, predicted))
    r2 = (st - sr) / st if st > 0 else 1.0
    std_error = math.sqrt(sr / (n - n_coefficients)) if n > n_coefficients else None
    return st, sr, r2, std_error


def _number(v: float) -> str:
    return f"{v:.6g}"


def _signed(v: float) -> str:
    return f"- {_number(-v)}" if v < 0 else f"+ {_number(v)}"


def linear_fit(xs: list[float], ys: list[float]) -> FitResult:
    """y = a0 + a1 x."""
    _check(xs, ys, 2)
    line = fit_line(xs, ys)
    predicted = [line.a0 + line.a1 * x for x in xs]
    st, sr, r2, se = _quality(ys, predicted, 2)
    equation = f"y = {_number(line.a0)} {_signed(line.a1)} x"
    return FitResult("linear", {"a0": line.a0, "a1": line.a1}, equation, xs, ys, xs, ys, line, None,
                     predicted, st, sr, r2, se)


def polynomial_fit(xs: list[float], ys: list[float], degree: int) -> FitResult:
    """y = a0 + a1 x + ... + am x^m. The normal equations are
        sum over k of (Σ x^(j+k)) a_k = Σ x^j y      for j = 0 ... m
    and are solved with LU decomposition."""
    if degree < 1:
        raise ValueError("The degree must be at least 1.")
    _check(xs, ys, degree + 1)
    if len(set(xs)) <= degree:
        raise ValueError(f"A degree {degree} polynomial needs at least {degree + 1} different x values.")
    m = degree
    matrix = [[sum(x ** (j + k) for x in xs) for k in range(m + 1)] for j in range(m + 1)]
    rhs = [sum((x**j) * y for x, y in zip(xs, ys)) for j in range(m + 1)]
    coefficients = lu_solve(matrix, rhs).x
    predicted = []
    for x in xs:
        value = 0.0
        for k in range(m + 1):
            value += coefficients[k] * x**k
        predicted.append(value)
    st, sr, r2, se = _quality(ys, predicted, m + 1)
    parts = [_number(coefficients[0])]
    for k in range(1, m + 1):
        power = "x" if k == 1 else f"x^{k}"
        parts.append(f"{_signed(coefficients[k])} {power}")
    equation = "y = " + " ".join(parts)
    normal = [row + [r] for row, r in zip(matrix, rhs)]
    return FitResult("polynomial", {f"a{k}": c for k, c in enumerate(coefficients)}, equation, xs, ys, xs, ys,
                     None, normal, predicted, st, sr, r2, se)


def exponential_fit(xs: list[float], ys: list[float]) -> FitResult:
    """y = a e^(b x), by fitting the line ln y = ln a + b x."""
    _check(xs, ys, 2)
    if any(y <= 0 for y in ys):
        raise ValueError("The exponential model needs every y to be positive (it takes ln y).")
    big_y = [math.log(y) for y in ys]
    line = fit_line(xs, big_y)
    a, b = math.exp(line.a0), line.a1
    predicted = [a * math.exp(b * x) for x in xs]
    st, sr, r2, se = _quality(ys, predicted, 2)
    return FitResult("exponential", {"a": a, "b": b}, f"y = {_number(a)} e^({_number(b)} x)", xs, ys, xs, big_y,
                     line, None, predicted, st, sr, r2, se)


def power_fit(xs: list[float], ys: list[float]) -> FitResult:
    """y = a x^b, by fitting the line log10 y = log10 a + b log10 x."""
    _check(xs, ys, 2)
    if any(x <= 0 for x in xs) or any(y <= 0 for y in ys):
        raise ValueError("The power model needs every x and y to be positive (it takes logs).")
    big_x = [math.log10(x) for x in xs]
    big_y = [math.log10(y) for y in ys]
    line = fit_line(big_x, big_y)
    a, b = 10**line.a0, line.a1
    predicted = [a * x**b for x in xs]
    st, sr, r2, se = _quality(ys, predicted, 2)
    return FitResult("power", {"a": a, "b": b}, f"y = {_number(a)} x^{_number(b)}", xs, ys, big_x, big_y,
                     line, None, predicted, st, sr, r2, se)


def model_value(result: FitResult, x: float) -> float | None:
    """The fitted model at any x (None where it is undefined, e.g. a power model at x <= 0)."""
    c = result.coefficients
    try:
        if result.model == "linear":
            return c["a0"] + c["a1"] * x
        if result.model == "polynomial":
            return sum(c[f"a{k}"] * x**k for k in range(len(c)))
        if result.model == "exponential":
            return c["a"] * math.exp(c["b"] * x)
        if result.model == "power":
            return c["a"] * x ** c["b"] if x > 0 else None
    except OverflowError:
        return None
    return None
