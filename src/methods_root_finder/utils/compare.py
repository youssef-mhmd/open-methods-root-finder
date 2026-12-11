"""Method comparison rows and error series (PRD 6.5). Moved here from the old gui/compare_panel.py."""

from __future__ import annotations

from ..core.analysis import convergence_order, evaluations
from ..core.result import Result
from .formatting import fmt

COMPARE_COLUMNS = ("Method", "Status", "Iterations", "Root", "Final error (%)", "Order p", "f evaluations", "Time (ms)")


def order_text(result: Result) -> str:
    p = convergence_order(result)
    return "—" if p is None else f"{p:.3f}"


def comparison_rows(results: list[Result], decimals: int) -> list[tuple[str, ...]]:
    rows = []
    for r in results:
        final_error = r.iterations[-1].error if r.iterations else None
        rows.append(
            (
                r.method,
                "Converged" if r.converged else "Failed",
                str(len(r.iterations)),
                fmt(r.root, decimals),
                fmt(final_error, decimals),
                order_text(r),
                str(evaluations(r)),
                f"{r.elapsed_ms:.3f}",
            )
        )
    return rows


def error_series(result: Result) -> tuple[list[int], list[float]]:
    """(iteration number from 1, error %) pairs that a log axis can show (positive only)."""
    iters, errors = [], []
    for it in result.iterations:
        if it.error is not None and it.error > 0:
            iters.append(it.i + 1)
            errors.append(it.error)
    return iters, errors
