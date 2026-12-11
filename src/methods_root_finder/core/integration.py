"""Numerical integration: the composite trapezoidal rule and Simpson's 1/3 rule.

Both split [a, b] into n equal strips of width h = (b - a) / n, evaluate f at the
n + 1 points x_i = a + i h, and add the values up with weights:

    Trapezoidal: I ≈ h/2 [f(x0) + 2 f(x1) + 2 f(x2) + ... + 2 f(x_(n-1)) + f(xn)]
    Simpson 1/3: I ≈ h/3 [f(x0) + 4 f(x1) + 2 f(x2) + 4 f(x3) + ... + 4 f(x_(n-1)) + f(xn)]   (n even)

The trapezoidal rule joins the points with straight lines; Simpson's rule fits a parabola
through each pair of strips, so it is exact for polynomials up to degree 3.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class IntegrationResult:
    method: str
    a: float
    b: float
    n: int  # number of strips
    h: float  # strip width
    xs: list[float]  # x0 ... xn
    fxs: list[float]  # f(x0) ... f(xn)
    weights: list[int]  # the multiplier of each f(x_i) inside the brackets
    total: float  # the bracket: sum of weight * f(x_i)
    value: float  # the integral estimate


def _points(f: Callable[[float], float], a: float, b: float, n: int) -> tuple[float, list[float], list[float]]:
    """Strip width h, the points x_i = a + i h, and f at each point."""
    if n < 1:
        raise ValueError("The number of strips n must be at least 1.")
    if a == b:
        raise ValueError("a and b must be different.")
    h = (b - a) / n
    xs = [a + i * h for i in range(n + 1)]
    fxs = []
    for x in xs:
        y = f(x)
        if not math.isfinite(y):
            raise ValueError(f"f(x) is undefined at x = {x:g}.")
        fxs.append(y)
    return h, xs, fxs


def trapezoidal(f: Callable[[float], float], a: float, b: float, n: int) -> IntegrationResult:
    """Composite trapezoidal rule with n strips."""
    h, xs, fxs = _points(f, a, b, n)
    weights = [1] + [2] * (n - 1) + [1]  # the two ends once, every inside point twice
    total = 0.0
    for w, y in zip(weights, fxs):
        total += w * y
    return IntegrationResult("Trapezoidal", a, b, n, h, xs, fxs, weights, total, h / 2 * total)


def simpson(f: Callable[[float], float], a: float, b: float, n: int) -> IntegrationResult:
    """Composite Simpson's 1/3 rule with n strips (n must be even)."""
    if n < 2 or n % 2 != 0:
        raise ValueError("Simpson's 1/3 rule needs an even number of strips n (2, 4, 6, ...).")
    h, xs, fxs = _points(f, a, b, n)
    weights = []
    for i in range(n + 1):
        if i == 0 or i == n:
            weights.append(1)  # the two ends
        elif i % 2 == 1:
            weights.append(4)  # odd points: the middle of each parabola
        else:
            weights.append(2)  # even inside points: shared by two parabolas
    total = 0.0
    for w, y in zip(weights, fxs):
        total += w * y
    return IntegrationResult("Simpson's 1/3", a, b, n, h, xs, fxs, weights, total, h / 3 * total)
