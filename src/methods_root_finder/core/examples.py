"""Classic textbook problems for the "Load Example" button (PRD 7.6)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Example:
    """A ready-made problem. Loading it fills every input, so each method gets settings that suit it.

    ``x_prev`` is x(-1) for Secant and also the other end of Bisection's interval [x_prev, x0],
    so it is chosen to bracket the root. ``x0`` is never 0 because Modified Secant's step δ·x0
    would then be zero.
    """

    label: str
    function: str
    x0: float
    x_prev: float  # x(-1) for Secant; with x0 it is Bisection's interval
    method: str = "all"  # the method option selected when the example loads


EXAMPLES: tuple[Example, ...] = (
    # Every example converges with all four methods using the settings below.
    Example("Cubic (normal case)", "x**3 - 2*x - 5", 2.0, 3.0),
    Example("exp(-x) = x", "exp(-x) - x", 1.0, 0.0),
    Example("cos(x) = x", "cos(x) - x", 1.0, 0.0),
    Example("Square root of 2", "x**2 - 2", 1.0, 2.0),
    Example("ln(x) = 1 (finds e)", "log(x) - 1", 2.0, 3.0),
    Example("Cubic with a negative root", "x**3 - 2*x + 2", -2.0, -1.0),
    Example("atan(x) = 0", "atan(x)", 1.0, -0.5),
    Example("Quadratic (root at 3)", "x**2 - 2*x - 3", 2.5, 4.0),
)
