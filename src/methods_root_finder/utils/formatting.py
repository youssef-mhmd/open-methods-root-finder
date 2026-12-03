"""Number formatting and table layout shared by the GUI tables and the exports (no Tk)."""

from __future__ import annotations

from ..core.result import Iteration, Result

NEWTON_COLUMNS = ("i", "x(i)", "f(x(i))", "f'(x(i))", "x(i+1)", "Error (%)")
SECANT_COLUMNS = ("i", "x(i-1)", "x(i)", "f(x(i-1))", "f(x(i))", "x(i+1)", "Error (%)")
MODIFIED_SECANT_COLUMNS = ("i", "x(i)", "f(x(i))", "f'(x(i)) ≈", "x(i+1)", "Error (%)")
BISECTION_COLUMNS = ("i", "a", "b", "f(a)", "f(b)", "x_r", "Error (%)")


def fmt(value: float | None, decimals: int) -> str:
    """Fixed-point normally; scientific for very large or very small non-zero values."""
    if value is None:
        return "—"
    magnitude = abs(value)
    if magnitude >= 1e7 or (0 < magnitude < 10.0 ** -decimals):
        return f"{value:.{decimals}e}"
    text = f"{value:.{decimals}f}"
    return text[1:] if text.startswith("-") and float(text) == 0 else text  # no "-0.000"


def _two_point(it: Iteration) -> tuple[float | None, ...]:
    # Secant: x(i-1), x(i), f(x(i-1)), f(x(i)). Bisection stores a, b, f(a), f(b) in the same fields.
    return (it.x_prev, it.x, it.fx_prev, it.fx, it.x_next, it.error)


def _one_point(it: Iteration) -> tuple[float | None, ...]:
    return (it.x, it.fx, it.dfx, it.x_next, it.error)


_LAYOUTS = {
    "Secant": (SECANT_COLUMNS, _two_point),
    "Bisection": (BISECTION_COLUMNS, _two_point),
    "Modified Secant": (MODIFIED_SECANT_COLUMNS, _one_point),
}


def table_rows(result: Result, decimals: int) -> tuple[tuple[str, ...], list[tuple[str, ...]]]:
    """Column headings and formatted rows for a result, depending on its method."""
    columns, values = _LAYOUTS.get(result.method, (NEWTON_COLUMNS, _one_point))
    rows = [(str(it.i), *(fmt(v, decimals) for v in values(it))) for it in result.iterations]
    return columns, rows
