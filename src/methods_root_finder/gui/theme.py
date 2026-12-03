"""Light and dark themes (PRD bonus 8) for ttk widgets and the matplotlib figures.

Uses the cross-platform "clam" ttk theme in both modes, because the native
Windows/macOS themes ignore most colour settings.
"""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk

from matplotlib.axes import Axes
from matplotlib.figure import Figure


@dataclass(frozen=True)
class Palette:
    name: str
    bg: str  # window and panels
    field: str  # entries, tables
    fg: str  # text
    muted: str  # hints, previews
    select: str  # selected rows, pressed buttons
    final_row: str  # highlighted last table row
    ok: str
    error: str
    plot_bg: str
    axis: str  # the x-axis line, spines, ticks
    grid: str


LIGHT = Palette(
    name="light", bg="#f3f3f3", field="#ffffff", fg="#1e1e1e", muted="#6b6b6b", select="#cfe3ff",
    final_row="#fff2a8", ok="#1b7f3b", error="#b00020", plot_bg="#ffffff", axis="#1e1e1e", grid="#b0b0b0",
)
DARK = Palette(
    name="dark", bg="#1f2125", field="#2b2e33", fg="#e6e6e6", muted="#9a9a9a", select="#3d5a80",
    final_row="#5a4d1a", ok="#5fd38d", error="#ff7a8a", plot_bg="#24272b", axis="#d0d0d0", grid="#4a4d52",
)

_current = LIGHT


def current() -> Palette:
    return _current


def set_current(palette: Palette) -> None:
    global _current
    _current = palette


def apply_ttk(root: tk.Misc, p: Palette | None = None) -> None:
    """Restyle every ttk widget class the app uses."""
    p = p or _current
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=p.bg, foreground=p.fg, fieldbackground=p.field, bordercolor=p.grid,
                    lightcolor=p.bg, darkcolor=p.bg, troughcolor=p.field, insertcolor=p.fg)
    style.map(".", background=[("active", p.select)], foreground=[("disabled", p.muted)])
    for cls in ("TEntry", "TSpinbox", "TCombobox"):
        style.configure(cls, fieldbackground=p.field, foreground=p.fg, arrowcolor=p.fg)
        style.map(cls, fieldbackground=[("readonly", p.bg)], foreground=[("readonly", p.fg)])
    style.configure("TButton", background=p.field, padding=(8, 3))
    style.map("TButton", background=[("pressed", p.select), ("active", p.select)])
    for cls in ("TRadiobutton", "TCheckbutton"):
        style.configure(cls, indicatorbackground=p.field, indicatorforeground=p.fg)
        style.map(cls, background=[("active", p.bg)], indicatorbackground=[("selected", p.select)])
    style.configure("TLabelframe.Label", foreground=p.fg, background=p.bg)
    style.configure("TNotebook.Tab", background=p.bg, padding=(10, 3))
    style.map("TNotebook.Tab", background=[("selected", p.field)])
    style.configure("Treeview", background=p.field, fieldbackground=p.field, foreground=p.fg)
    style.map("Treeview", background=[("selected", p.select)], foreground=[("selected", p.fg)])
    style.configure("Treeview.Heading", background=p.bg, foreground=p.fg)
    style.map("Treeview.Heading", background=[("active", p.select)])
    style.configure("Muted.TLabel", foreground=p.muted)
    style.configure("Key.TButton", padding=(2, 1))
    root.option_add("*TCombobox*Listbox.background", p.field)
    root.option_add("*TCombobox*Listbox.foreground", p.fg)
    if isinstance(root, (tk.Tk, tk.Toplevel)):
        root.configure(background=p.bg)


def recolor_tk(widget: tk.Misc, p: Palette | None = None) -> None:
    """Classic Tk widgets (the matplotlib toolbar) ignore ttk styles: colour them directly."""
    p = p or _current
    for w in (widget, *widget.winfo_children()):
        for option, value in (("background", p.bg), ("foreground", p.fg), ("activebackground", p.select),
                              ("selectcolor", p.field)):
            try:
                w.configure(**{option: value})
            except tk.TclError:
                pass
        if w is not widget:
            recolor_tk(w, p)


def style_axes(figure: Figure, axes: list[Axes], p: Palette | None = None) -> None:
    """Colour a figure after drawing; ax.clear() resets some of these, so call it on every draw."""
    p = p or _current
    figure.set_facecolor(p.bg)
    for ax in axes:
        ax.set_facecolor(p.plot_bg)
        ax.tick_params(colors=p.axis, which="both")
        for spine in ax.spines.values():
            spine.set_color(p.axis)
        ax.xaxis.label.set_color(p.fg)
        ax.yaxis.label.set_color(p.fg)
        ax.title.set_color(p.fg)
        for line in ax.get_xgridlines() + ax.get_ygridlines():
            line.set_color(p.grid)
        legend = ax.get_legend()
        if legend:
            legend.get_frame().set_facecolor(p.plot_bg)
            legend.get_frame().set_edgecolor(p.grid)
            for text in legend.get_texts():
                text.set_color(p.fg)
