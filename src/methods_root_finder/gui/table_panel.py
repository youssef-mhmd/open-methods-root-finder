"""Iteration tables (PRD 6.2): one ttk.Treeview tab per method that was run."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from ..core.result import Result
from ..utils.formatting import NEWTON_COLUMNS, SECANT_COLUMNS, fmt, table_rows  # noqa: F401  (re-exported)
from . import theme

DEFAULT_DECIMALS = 6


class TablePanel(ttk.Frame):
    """Decimal-places control above a notebook holding one table per method."""

    def __init__(self, master: tk.Misc, on_decimals_change: Callable[[], None] | None = None) -> None:
        super().__init__(master, padding=(4, 4))
        self._results: list[Result] = []
        self._on_decimals_change = on_decimals_change
        self.trees: dict[str, ttk.Treeview] = {}

        bar = ttk.Frame(self)
        bar.pack(fill="x")
        ttk.Label(bar, text="Decimal places:").pack(side="left")
        self.decimals_var = tk.IntVar(value=DEFAULT_DECIMALS)
        ttk.Spinbox(bar, from_=0, to=15, width=4, textvariable=self.decimals_var, command=self._decimals_changed).pack(
            side="left", padx=4
        )

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, pady=(4, 0))

    @property
    def decimals(self) -> int:
        try:
            return max(0, min(15, int(self.decimals_var.get())))
        except (tk.TclError, ValueError):
            return DEFAULT_DECIMALS

    def show(self, results: list[Result]) -> None:
        self._results = list(results)
        self._render()

    def clear(self) -> None:
        self.show([])

    def refresh(self) -> None:
        """Rebuild the tables, e.g. after a theme change."""
        self._render()

    def _decimals_changed(self) -> None:
        self._render()
        if self._on_decimals_change:
            self._on_decimals_change()

    def _render(self) -> None:
        for tab in self.notebook.tabs():
            self.notebook.forget(tab)
        self.trees.clear()
        for result in self._results:
            frame = ttk.Frame(self.notebook)
            self.notebook.add(frame, text=result.method)
            self.trees[result.method] = self._build_tree(frame, result)

    def _build_tree(self, frame: ttk.Frame, result: Result) -> ttk.Treeview:
        columns, rows = table_rows(result, self.decimals)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=50 if col == "i" else 120, anchor="e", stretch=col != "i")
        tree.tag_configure("final", background=theme.current().final_row)
        for n, row in enumerate(rows):
            tree.insert("", "end", values=row, tags=("final",) if n == len(rows) - 1 else ())

        yscroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        xscroll = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return tree
