"""Method comparison (PRD 6.5): summary rows and a log-scale convergence chart."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from ..core.analysis import convergence_order, discussion_text, evaluations
from ..core.result import Result
from . import theme
from .plot_panel import METHOD_COLORS
from ..utils.formatting import fmt

COMPARE_COLUMNS = ("Method", "Status", "Iterations", "Root", "Final error (%)", "Order p", "f evaluations", "Time (ms)")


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
                _order_text(r),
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


class ComparePanel(ttk.Frame):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=4)
        self._results: list[Result] = []

        self.tree = ttk.Treeview(self, columns=COMPARE_COLUMNS, show="headings", height=4)
        for col in COMPARE_COLUMNS:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=140 if col == "Method" else 100, anchor="w" if col in ("Method", "Status") else "e")
        self.tree.pack(fill="x")

        # The written comparison lives in its own tab (added by App) so it has the full width.
        self.discussion = DiscussionPanel(master)

        self.figure = Figure(figsize=(6, 2.5), dpi=100, layout="tight")
        self.axes = self.figure.add_subplot()
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, pady=(4, 0))
        self.clear()

    def show(self, results: list[Result], decimals: int) -> None:
        self._results = list(results)
        self.refresh(decimals)

    def refresh(self, decimals: int) -> None:
        """Re-render the summary rows (e.g. after the decimal places change) and the chart."""
        self.tree.delete(*self.tree.get_children())
        for row in comparison_rows(self._results, decimals):
            self.tree.insert("", "end", values=row)
        self.discussion.show(self._results)
        self._draw_chart()

    def clear(self) -> None:
        self._results = []
        self.tree.delete(*self.tree.get_children())
        self.discussion.clear()
        self._draw_chart()

    def _draw_chart(self) -> None:
        ax = self.axes
        ax.clear()
        ax.set_xlabel("Iteration")
        ax.set_ylabel("Error (%)")
        ax.grid(True, which="both", alpha=0.3)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))  # iterations are whole numbers
        plotted = False
        for r in self._results:
            iters, errors = error_series(r)
            if iters:
                ax.semilogy(iters, errors, "o-", color=METHOD_COLORS.get(r.method), label=r.method)
                plotted = True
        if plotted:
            ax.legend(fontsize="small", loc="center left", bbox_to_anchor=(1.01, 0.5))  # outside: never hides a curve
            ax.set_title("Convergence: error vs iteration")
        else:
            ax.set_yscale("log")
            ax.set_title("Select Both and press Solve to compare the methods")
        theme.style_axes(self.figure, [ax])
        self.canvas.draw_idle()


class DiscussionPanel(ttk.Frame):
    """Written comparison: accuracy, iterations, efficiency and convergence of the last run."""

    EMPTY = "Solve with Both (compare) or Compare all to see a written comparison of the methods here."

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)
        self.text_var = tk.StringVar(value=self.EMPTY)
        self.label = ttk.Label(self, textvariable=self.text_var, justify="left", anchor="nw")
        self.label.pack(fill="both", expand=True)
        # Wrap to the tab's width whenever it is resized.
        self.label.bind("<Configure>", lambda e: self.label.configure(wraplength=max(200, e.width - 8)))

    def show(self, results: list[Result]) -> None:
        self.text_var.set(discussion_text(results) or self.EMPTY)

    def clear(self) -> None:
        self.text_var.set(self.EMPTY)


def _order_text(result: Result) -> str:
    p = convergence_order(result)
    return "—" if p is None else f"{p:.3f}"
