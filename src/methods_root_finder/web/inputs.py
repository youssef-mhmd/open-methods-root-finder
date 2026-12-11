"""Reading the form, running the chosen methods and writing the Result summary.

Moved here from the old gui/input_panel.py and gui/app.py, without the Tkinter parts.
The checks and messages are the same as in the desktop app.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..animation.problem import Problem
from ..core._common import DEFAULT_MAX_ITER, DEFAULT_TOL
from ..core.analysis import convergence_order
from ..core.bisection import bisection
from ..core.modified_secant import DEFAULT_DELTA, modified_secant
from ..core.newton import newton
from ..core.parser import ParsedFunction, parse_function
from ..core.result import Result
from ..core.secant import secant
from ..utils.formatting import fmt

DEFAULT_SCAN = (-10.0, 10.0)

# value -> label, in display order
METHODS = {
    "newton": "Newton-Raphson",
    "secant": "Secant",
    "modsecant": "Modified Secant",
    "bisection": "Bisection",
    "both": "Both (compare)",
    "all": "Compare all",
}
NEEDS_X_PREV = {"secant", "bisection", "both", "all"}
NEEDS_DELTA = {"modsecant", "all"}
MAX_ITER_TIP = ("Tip: raise Max iterations, start closer to the root (see the plot), "
                "or use Suggest settings to find starting values.")


class InputError(ValueError):
    """A form field holds an invalid value; the message is shown to the user."""


@dataclass
class Form:
    """The form exactly as typed (strings), as the page sends it."""

    function: str = ""
    derivative: str | None = None  # None: use the automatic f'(x)
    method: str = "newton"
    x0: str = ""
    x_prev: str = ""
    delta: str = f"{DEFAULT_DELTA:g}"
    tol: str = f"{DEFAULT_TOL:g}"
    max_iter: str = str(DEFAULT_MAX_ITER)
    scan_from: str = f"{DEFAULT_SCAN[0]:g}"
    scan_to: str = f"{DEFAULT_SCAN[1]:g}"


@dataclass
class SolveInputs:
    func: ParsedFunction
    method: str  # a key of METHODS
    x0: float
    x_prev: float | None  # x(-1) for Secant, a for Bisection; None when not needed
    tol: float
    max_iter: int
    delta: float = DEFAULT_DELTA  # Modified Secant perturbation fraction

    def describe(self) -> list[str]:
        """Human-readable input lines for the PDF report."""
        lines = [f"f(x) = {self.func.text}", f"f'(x) = {self.func.derivative_text}",
                 f"method: {METHODS[self.method]}", f"x0 = {self.x0:g}"]
        if self.x_prev is not None:
            lines.append(f"x(-1) / a = {self.x_prev:g}")
        if self.method in NEEDS_DELTA:
            lines.append(f"δ = {self.delta:g}")
        lines += [f"tolerance = {self.tol:g} %", f"max iterations = {self.max_iter}"]
        return lines

    def starts(self) -> list[float]:
        return [self.x0] + ([self.x_prev] if self.x_prev is not None else [])


def number(text: str, name: str) -> float:
    try:
        value = float(str(text).strip())
    except ValueError:
        raise InputError(f"{name} must be a number.") from None
    if not math.isfinite(value):
        raise InputError(f"{name} must be a finite number.")
    return value


def read(form: Form) -> SolveInputs:
    """Validate every field. Raises ParseError or InputError with a user-facing message."""
    func = parse_function(form.function, derivative=form.derivative)
    method = form.method
    if method not in METHODS:
        raise InputError("Choose a method.")
    x0_name, x_prev_name = ("b", "a") if method == "bisection" else ("x0", "x(-1)")
    x0 = number(form.x0, x0_name)
    x_prev = number(form.x_prev, x_prev_name) if method in NEEDS_X_PREV else None
    delta = DEFAULT_DELTA
    if method in NEEDS_DELTA:
        delta = number(form.delta, "δ")
        if delta <= 0:
            raise InputError("δ must be positive, e.g. 0.01.")
    tol = number(form.tol, "Tolerance")
    if tol < 0:
        raise InputError("Tolerance must be zero or positive.")
    try:
        max_iter = int(str(form.max_iter).strip())
    except ValueError:
        raise InputError("Max iterations must be a whole number.") from None
    if not 1 <= max_iter <= 10_000:
        raise InputError("Max iterations must be between 1 and 10000.")
    return SolveInputs(func, method, x0, x_prev, tol, max_iter, delta)


def scan_interval(form: Form) -> tuple[float, float]:
    """The scan interval, or the default one when a field is not a number."""
    try:
        return number(form.scan_from, "Scan start"), number(form.scan_to, "Scan end")
    except InputError:
        return DEFAULT_SCAN


def run_methods(inputs: SolveInputs) -> list[Result]:
    """Run every method the chosen option asks for, in a fixed order."""
    m, f = inputs.method, inputs.func
    common = {"tol": inputs.tol, "max_iter": inputs.max_iter}
    results: list[Result] = []
    if m in ("newton", "both", "all"):
        results.append(newton(f, inputs.x0, **common))
    if m in ("secant", "both", "all"):
        assert inputs.x_prev is not None
        results.append(secant(f, inputs.x_prev, inputs.x0, **common))
    if m in ("modsecant", "all"):
        results.append(modified_secant(f, inputs.x0, delta=inputs.delta, **common))
    if m in ("bisection", "all"):
        assert inputs.x_prev is not None
        results.append(bisection(f, inputs.x_prev, inputs.x0, **common))
    return results


def summary(result: Result, func: ParsedFunction, decimals: int, stepping: bool) -> dict:
    """One method's block in the Result box: status, message and the key numbers."""
    status = "in progress" if stepping else ("converged" if result.converged else "failed")
    lines: list[tuple[str, str]] = []
    if result.root is not None:
        lines.append(("root", fmt(result.root, decimals)))
        try:
            lines.append(("f(root)", fmt(func.f(result.root), decimals)))
        except ArithmeticError:
            pass
    lines.append(("iterations", str(len(result.iterations))))
    if result.iterations:
        lines.append(("final error", f"{fmt(result.iterations[-1].error, decimals)} %"))
    order = convergence_order(result)
    if order is not None and not stepping:
        lines.append(("order p", f"≈ {order:.3f}"))
    tip = MAX_ITER_TIP if not stepping and result.message.startswith("Did not converge") else None
    return {"status": status, "message": result.message, "lines": lines, "tip": tip}


def video_problem(form: Form, inputs: SolveInputs) -> Problem:
    """The form as an animation Problem (the text exactly as typed, for the video's title)."""
    x_prev = inputs.x_prev if inputs.x_prev is not None else inputs.x0 - 1.0
    return Problem(form.function.strip(), x0=inputs.x0, x_prev=x_prev, delta=inputs.delta, tol=inputs.tol,
                   max_iter=inputs.max_iter, scan=scan_interval(form), derivative=form.derivative)
