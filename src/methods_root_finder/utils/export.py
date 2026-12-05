"""CSV, PNG and PDF report export (PRD 6.6, bonus 10). No Tkinter here, so it is testable on its own."""

from __future__ import annotations

import csv
import textwrap
from os import PathLike

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

from ..core.analysis import convergence_order, discuss
from ..core.result import Result
from .formatting import fmt, table_rows

# One header for both methods, so a "Both" run fits in a single file.
# Cells that do not apply to a method (f'(x) for Secant, x(i-1) for Newton) are empty.
CSV_COLUMNS = ("Method", "i", "x(i-1)", "x(i)", "f(x(i-1))", "f(x(i))", "f'(x(i))", "x(i+1)", "Error (%)")


def _cell(value: float | None) -> str:
    # str() of a float round-trips exactly, so the CSV keeps full precision.
    return "" if value is None else str(value)


def write_csv(results: list[Result], path: str | PathLike[str]) -> None:
    """Write every iteration of every result to a CSV file."""
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(CSV_COLUMNS)
        for result in results:
            for it in result.iterations:
                values = (it.x_prev, it.x, it.fx_prev, it.fx, it.dfx, it.x_next, it.error)
                writer.writerow((result.method, it.i, *(_cell(v) for v in values)))


def save_plot(figure: Figure, path: str | PathLike[str]) -> None:
    """Save a matplotlib figure; the format follows the file extension (PNG by default)."""
    figure.savefig(path, dpi=150, bbox_inches="tight")


A4_PORTRAIT = (8.27, 11.69)
ROWS_PER_PAGE = 40


def write_report(
    path: str | PathLike[str],
    header: list[str],
    results: list[Result],
    figures: list[Figure],
    decimals: int,
) -> None:
    """One PDF: a summary page (inputs and results), each figure, then every iteration table."""
    with PdfPages(path) as pdf:
        pdf.savefig(_summary_page(header, results, decimals))
        if len(results) >= 2:
            pdf.savefig(_discussion_page(results))
        for figure in figures:
            pdf.savefig(figure)
        for result in results:
            for page in _table_pages(result, decimals):
                pdf.savefig(page)


def _summary_page(header: list[str], results: list[Result], decimals: int) -> Figure:
    fig = Figure(figsize=A4_PORTRAIT)
    lines = ["Open Methods Root Finder: report", "", "Inputs", *(f"    {h}" for h in header), ""]
    for r in results:
        order = convergence_order(r)
        final_error = r.iterations[-1].error if r.iterations else None
        lines += [
            r.method,
            f"    status: {r.message}",
            f"    root: {fmt(r.root, decimals)}",
            f"    iterations: {len(r.iterations)}",
            f"    final error: {fmt(final_error, decimals)} %",
            f"    order p: {'—' if order is None else f'{order:.3f}'}",
            f"    time: {r.elapsed_ms:.3f} ms",
            "",
        ]
    fig.text(0.08, 0.95, lines[0], fontsize=16, weight="bold", va="top")
    fig.text(0.08, 0.91, "\n".join(lines[2:]), fontsize=10, va="top", family="monospace")
    return fig


def _discussion_page(results: list[Result]) -> Figure:
    """The written comparison: accuracy, iterations, efficiency and convergence."""
    fig = Figure(figsize=A4_PORTRAIT)
    fig.text(0.08, 0.95, "Discussion", fontsize=16, weight="bold", va="top")
    y = 0.90
    for heading, body in discuss(results):
        fig.text(0.08, y, heading, fontsize=12, weight="bold", va="top")
        wrapped = textwrap.fill(body, width=95)
        fig.text(0.08, y - 0.025, wrapped, fontsize=9.5, va="top")
        y -= 0.05 + 0.017 * (wrapped.count("\n") + 1)
    return fig


def _table_pages(result: Result, decimals: int) -> list[Figure]:
    columns, rows = table_rows(result, decimals)
    chunks = [rows[i : i + ROWS_PER_PAGE] for i in range(0, len(rows), ROWS_PER_PAGE)] or [[]]
    pages = []
    for n, chunk in enumerate(chunks, start=1):
        fig = Figure(figsize=A4_PORTRAIT)
        ax = fig.add_axes((0.05, 0.05, 0.9, 0.88))
        ax.axis("off")
        title = f"{result.method}: iterations" + (f" (page {n} of {len(chunks)})" if len(chunks) > 1 else "")
        fig.text(0.05, 0.96, title, fontsize=13, weight="bold", va="top")
        if chunk:
            table = ax.table(cellText=chunk, colLabels=columns, loc="upper center", cellLoc="right")
            table.auto_set_font_size(False)
            table.set_fontsize(7.5)
            table.scale(1, 1.25)
        else:
            ax.text(0, 1, result.message, va="top")
        pages.append(fig)
    return pages
