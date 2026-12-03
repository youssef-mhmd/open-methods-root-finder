"""Data classes shared by the solvers and the GUI (PRD section 10)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Iteration:
    """One step of a root-finding method."""

    i: int
    x_prev: float | None  # Secant only: x(i-1)
    x: float  # x(i)
    fx: float  # f(x(i))
    dfx: float | None  # Newton only: f'(x(i))
    x_next: float  # x(i+1)
    error: float | None  # approximate relative error in %, None when x(i+1) == 0
    fx_prev: float | None = None  # Secant only: f(x(i-1)); not in the PRD model but the table needs it


@dataclass
class Result:
    """Outcome of one solver run. Failures are reported here, never raised."""

    method: str
    root: float | None
    iterations: list[Iteration] = field(default_factory=list)
    converged: bool = False
    message: str = ""
    elapsed_ms: float = 0.0
