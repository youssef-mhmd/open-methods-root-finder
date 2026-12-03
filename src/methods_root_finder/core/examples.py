"""Classic textbook problems for the "Load Example" button (PRD 7.6)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Example:
    label: str
    function: str
    x0: float
    x_prev: float  # x(-1), used by Secant


EXAMPLES: tuple[Example, ...] = (
    Example("Cubic (normal case)", "x**3 - 2*x - 5", 2.0, 3.0),
    Example("exp(-x) = x", "exp(-x) - x", 0.0, 1.0),
    Example("cos(x) = x", "cos(x) - x", 1.0, 0.0),
    Example("Newton cycles between 0 and 1", "x**3 - 2*x + 2", 0.0, -1.0),
    Example("Newton diverges", "atan(x)", 1.5, 1.0),
    Example("Zero derivative at x0", "x**2 - 4", 0.0, 1.0),
)
