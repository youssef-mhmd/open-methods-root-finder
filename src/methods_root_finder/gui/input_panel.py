"""Function and parameter inputs (PRD 6.1), plus the example library and auto-guess helper."""

from __future__ import annotations

import math
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from tkinter import ttk

from ..core._common import DEFAULT_MAX_ITER, DEFAULT_TOL
from ..core.analysis import find_sign_changes
from ..core.examples import EXAMPLES
from ..core.modified_secant import DEFAULT_DELTA
from ..animation.render import QUALITY_LABELS
from ..core.parser import ParseError, ParsedFunction, parse_function

PREVIEW_DELAY_MS = 250
FUNCTION_HINT = "e.g.  x^3 - 2x - 5   e^-x = x   x sin x   |x| - 1"

# Insert buttons under f(x): (label, text before the cursor, text after the cursor).
# A selection in the entry is wrapped, e.g. select "x+1" and press √ to get sqrt(x+1).
KEYPAD = [
    ("x²", "^2", ""), ("xⁿ", "^", ""), ("√", "sqrt(", ")"), ("|x|", "abs(", ")"),
    ("eˣ", "e^(", ")"), ("ln", "ln(", ")"), ("sin", "sin(", ")"), ("cos", "cos(", ")"),
    ("tan", "tan(", ")"), ("π", "pi", ""), ("( )", "(", ")"),
]
DEFAULT_SCAN = (-10.0, 10.0)

# value -> label, in display order (two columns of radio buttons)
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


class InputError(ValueError):
    """A parameter field holds an invalid value; the message is shown to the user."""


@dataclass
class SolveInputs:
    func: ParsedFunction
    method: str  # a key of METHODS
    x0: float
    x_prev: float | None  # x(-1) for Secant, a for Bisection; None when not needed
    tol: float
    max_iter: int
    delta: float = DEFAULT_DELTA  # Modified Secant perturbation fraction

    def key(self) -> tuple:
        """Identifies a problem setup, so step mode can tell when the inputs changed."""
        return (self.func.text, self.func.derivative_text, self.method, self.x0, self.x_prev,
                self.tol, self.max_iter, self.delta)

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


def _number(text: str, name: str) -> float:
    try:
        value = float(text.strip())
    except ValueError:
        raise InputError(f"{name} must be a number.") from None
    if not math.isfinite(value):
        raise InputError(f"{name} must be a finite number.")
    return value


class InputPanel(ttk.LabelFrame):
    def __init__(
        self,
        master: tk.Misc,
        on_solve: Callable[[], None],
        on_clear: Callable[[], None],
        on_step: Callable[[], None],
        on_play: Callable[[], None],
        on_video: Callable[[], None] = lambda: None,
    ) -> None:
        super().__init__(master, text="Input", padding=8)
        self._preview_job: str | None = None
        self._example_index = -1

        self.function_var = tk.StringVar()
        self.derivative_var = tk.StringVar()
        self.edit_derivative_var = tk.BooleanVar(value=False)
        self.method_var = tk.StringVar(value="newton")
        self.x0_var = tk.StringVar()
        self.x_prev_var = tk.StringVar()
        self.delta_var = tk.StringVar(value=f"{DEFAULT_DELTA:g}")
        self.tol_var = tk.StringVar(value=f"{DEFAULT_TOL:g}")
        self.max_iter_var = tk.StringVar(value=str(DEFAULT_MAX_ITER))
        self.example_var = tk.StringVar()
        self.scan_from_var = tk.StringVar(value=f"{DEFAULT_SCAN[0]:g}")
        self.scan_to_var = tk.StringVar(value=f"{DEFAULT_SCAN[1]:g}")
        self.suggest_var = tk.StringVar()

        self.columnconfigure(1, weight=1)
        row = 0
        ttk.Label(self, text="Example:").grid(row=row, column=0, sticky="w")
        self.example_box = ttk.Combobox(self, textvariable=self.example_var, state="readonly",
                                        values=[ex.label for ex in EXAMPLES])
        self.example_box.grid(row=row, column=1, columnspan=2, sticky="ew", pady=(0, 6))
        self.example_box.bind("<<ComboboxSelected>>", lambda _e: self.select_example(self.example_var.get()))

        row += 1
        ttk.Label(self, text="f(x):").grid(row=row, column=0, sticky="w")
        self.function_entry = ttk.Entry(self, textvariable=self.function_var)
        self.function_entry.grid(row=row, column=1, columnspan=2, sticky="ew", pady=2)

        row += 1
        keypad = ttk.Frame(self)
        keypad.grid(row=row, column=1, columnspan=2, sticky="w", pady=(0, 2))
        for n, (label, before, after) in enumerate(KEYPAD):
            ttk.Button(keypad, text=label, width=4, style="Key.TButton", takefocus=False,
                       command=lambda b=before, a=after: self.insert_into_function(b, a)).grid(
                row=n // 6, column=n % 6, padx=1, pady=1)

        row += 1
        ttk.Label(self, text=FUNCTION_HINT, style="Muted.TLabel", wraplength=300, justify="left").grid(
            row=row, column=1, columnspan=2, sticky="w")

        row += 1
        self.preview = ttk.Label(self, text="", font="TkFixedFont", justify="left", style="Muted.TLabel")
        self.preview.grid(row=row, column=1, columnspan=2, sticky="w", pady=(0, 4))

        row += 1
        ttk.Label(self, text="f'(x):").grid(row=row, column=0, sticky="w")
        self.derivative_entry = ttk.Entry(self, textvariable=self.derivative_var, state="readonly")
        self.derivative_entry.grid(row=row, column=1, sticky="ew", pady=2)
        ttk.Checkbutton(self, text="Edit", variable=self.edit_derivative_var, command=self._toggle_derivative).grid(
            row=row, column=2, sticky="w", padx=(4, 0)
        )

        row += 1
        ttk.Label(self, text="Method:").grid(row=row, column=0, sticky="nw", pady=(6, 0))
        methods = ttk.Frame(self)
        methods.grid(row=row, column=1, columnspan=2, sticky="w", pady=(6, 0))
        for n, (value, text) in enumerate(METHODS.items()):
            ttk.Radiobutton(methods, text=text, value=value, variable=self.method_var).grid(
                row=n // 2, column=n % 2, sticky="w", padx=(0, 8)
            )

        row += 1
        self.x0_label = ttk.Label(self, text="x0:")
        self.x0_label.grid(row=row, column=0, sticky="w", pady=(6, 2))
        ttk.Entry(self, textvariable=self.x0_var, width=14).grid(row=row, column=1, sticky="w", pady=(6, 2))

        row += 1
        self.x_prev_label = ttk.Label(self, text="x(-1):")
        self.x_prev_label.grid(row=row, column=0, sticky="w", pady=2)
        self.x_prev_entry = ttk.Entry(self, textvariable=self.x_prev_var, width=14)
        self.x_prev_entry.grid(row=row, column=1, sticky="w", pady=2)

        row += 1
        self.delta_label = ttk.Label(self, text="δ (fraction):")
        self.delta_label.grid(row=row, column=0, sticky="w", pady=2)
        self.delta_entry = ttk.Entry(self, textvariable=self.delta_var, width=14)
        self.delta_entry.grid(row=row, column=1, sticky="w", pady=2)

        row += 1
        ttk.Label(self, text="Tolerance (%):").grid(row=row, column=0, sticky="w", pady=2)
        ttk.Entry(self, textvariable=self.tol_var, width=14).grid(row=row, column=1, sticky="w", pady=2)

        row += 1
        ttk.Label(self, text="Max iterations:").grid(row=row, column=0, sticky="w", pady=2)
        ttk.Entry(self, textvariable=self.max_iter_var, width=14).grid(row=row, column=1, sticky="w", pady=2)

        row += 1
        scan = ttk.Frame(self)
        scan.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        ttk.Label(scan, text="Scan").pack(side="left")
        ttk.Entry(scan, textvariable=self.scan_from_var, width=6).pack(side="left", padx=2)
        ttk.Label(scan, text="to").pack(side="left")
        ttk.Entry(scan, textvariable=self.scan_to_var, width=6).pack(side="left", padx=2)
        ttk.Button(scan, text="Suggest guesses", command=self.suggest_guesses).pack(side="left", padx=(4, 0))
        row += 1
        ttk.Label(self, textvariable=self.suggest_var, style="Muted.TLabel", wraplength=300, justify="left").grid(
            row=row, column=0, columnspan=3, sticky="w"
        )

        row += 1
        buttons = ttk.Frame(self)
        buttons.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        ttk.Button(buttons, text="Solve", command=on_solve).pack(side="left")
        ttk.Button(buttons, text="Next Step", command=on_step).pack(side="left", padx=4)
        self.play_button = ttk.Button(buttons, text="▶ Play", command=on_play)
        self.play_button.pack(side="left")
        ttk.Button(buttons, text="Clear", command=on_clear).pack(side="left", padx=4)

        row += 1
        video = ttk.Frame(self)
        video.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        self.video_button = ttk.Button(video, text="🎬 Make Video", command=on_video)
        self.video_button.pack(side="left")
        self.video_quality_var = tk.StringVar(value=QUALITY_LABELS["low"])
        ttk.Combobox(video, textvariable=self.video_quality_var, state="readonly", width=13,
                     values=list(QUALITY_LABELS.values())).pack(side="left", padx=4)
        self.open_videos_button = ttk.Button(video, text="📂 Open folder")  # shown once videos exist
        row += 1
        self.video_status_var = tk.StringVar()
        self.video_status = ttk.Label(self, textvariable=self.video_status_var, style="Muted.TLabel",
                                      wraplength=300, justify="left")
        self.video_status.grid(row=row, column=0, columnspan=3, sticky="w")

        self.function_var.trace_add("write", lambda *_: self._schedule_preview())
        self.method_var.trace_add("write", lambda *_: self._update_method_fields())
        self._update_method_fields()

    # ----- live preview and derivative -------------------------------------------------

    def _schedule_preview(self) -> None:
        if self._preview_job is not None:
            self.after_cancel(self._preview_job)
        self._preview_job = self.after(PREVIEW_DELAY_MS, self.refresh_preview)

    def refresh_preview(self) -> None:
        """Show f(x) pretty-printed and, unless overridden, the automatic f'(x)."""
        self._preview_job = None
        text = self.function_var.get()
        try:
            func = parse_function(text)
        except ParseError as exc:
            self.preview.configure(text=f"⚠ {exc.hint}" if text.strip() and exc.hint else "")
            if not self.edit_derivative_var.get():
                self.derivative_var.set("")
            return
        self.preview.configure(text=func.pretty())
        if not self.edit_derivative_var.get():
            self.derivative_var.set(func.derivative_text)

    def insert_into_function(self, before: str, after: str = "") -> None:
        """Insert a keypad snippet at the cursor (wrapping any selection) and keep typing there."""
        entry = self.function_entry
        if entry.selection_present():
            start, end = entry.index("sel.first"), entry.index("sel.last")
            selected = entry.get()[start:end]
            entry.delete(start, end)
            entry.insert(start, before + selected + after)
            cursor = start + len(before) + len(selected) + len(after)
        else:
            start = entry.index("insert")
            entry.insert(start, before + after)
            cursor = start + len(before)
        entry.icursor(cursor)
        entry.focus_set()

    def _toggle_derivative(self) -> None:
        if self.edit_derivative_var.get():
            self.derivative_entry.configure(state="normal")
            self.derivative_entry.focus_set()
        else:
            self.derivative_entry.configure(state="readonly")
            self.refresh_preview()  # back to the automatic derivative

    def _update_method_fields(self) -> None:
        method = self.method_var.get()
        for label, entry, shown in (
            (self.x_prev_label, self.x_prev_entry, method in NEEDS_X_PREV),
            (self.delta_label, self.delta_entry, method in NEEDS_DELTA),
        ):
            if shown:
                label.grid()
                entry.grid()
            else:
                label.grid_remove()
                entry.grid_remove()
        # Bisection reads the same two fields as an interval [a, b].
        if method == "bisection":
            self.x_prev_label.configure(text="a:")
            self.x0_label.configure(text="b:")
        elif method == "all":
            self.x_prev_label.configure(text="x(-1) / a:")
            self.x0_label.configure(text="x0 / b:")
        else:
            self.x_prev_label.configure(text="x(-1):")
            self.x0_label.configure(text="x0:")

    # ----- examples and auto-guess -----------------------------------------------------

    def select_example(self, label: str) -> None:
        """Fill the form with the example that has this label."""
        for n, ex in enumerate(EXAMPLES):
            if ex.label == label:
                self._load(n)
                return

    def load_example(self) -> None:
        """Fill the form with the next example in the library."""
        self._load((self._example_index + 1) % len(EXAMPLES))

    def _load(self, index: int) -> None:
        self._example_index = index
        ex = EXAMPLES[index]
        self.example_var.set(ex.label)
        self.edit_derivative_var.set(False)
        self.derivative_entry.configure(state="readonly")
        self.function_var.set(ex.function)
        self.x0_var.set(f"{ex.x0:g}")
        self.x_prev_var.set(f"{ex.x_prev:g}")
        self.suggest_var.set("")
        self.refresh_preview()

    def suggest_guesses(self) -> None:
        """Scan the interval for sign changes and use the first one as x(-1), x0 (PRD bonus 7)."""
        try:
            func = parse_function(self.function_var.get())
            lo = _number(self.scan_from_var.get(), "Scan start")
            hi = _number(self.scan_to_var.get(), "Scan end")
        except (ParseError, InputError) as exc:
            self.suggest_var.set(str(exc))
            return
        brackets = find_sign_changes(func, lo, hi)
        if not brackets:
            self.suggest_var.set(f"No sign change in [{lo:g}, {hi:g}]. Try a wider interval.")
            return
        a, b = brackets[0]
        self.x_prev_var.set(f"{a:.6g}")
        self.x0_var.set(f"{b:.6g}")
        found = ", ".join(f"[{x:.4g}, {y:.4g}]" for x, y in brackets[:5])
        more = f" and {len(brackets) - 5} more" if len(brackets) > 5 else ""
        noun = "sign change" if len(brackets) == 1 else "sign changes"
        self.suggest_var.set(f"{len(brackets)} {noun}: {found}{more}. Using the first.")

    # ----- video options ---------------------------------------------------------------

    def video_quality(self) -> str:
        """The chosen video quality key ("low", "medium" or "high")."""
        label = self.video_quality_var.get()
        return next((key for key, text in QUALITY_LABELS.items() if text == label), "low")

    def scan_interval(self) -> tuple[float, float]:
        """The scan interval, or the default one when a field is not a number."""
        try:
            return _number(self.scan_from_var.get(), "Scan start"), _number(self.scan_to_var.get(), "Scan end")
        except InputError:
            return DEFAULT_SCAN

    # ----- reading and resetting -------------------------------------------------------

    def reset(self) -> None:
        self.function_var.set("")
        self.edit_derivative_var.set(False)
        self.derivative_entry.configure(state="readonly")
        self.derivative_var.set("")
        self.x0_var.set("")
        self.x_prev_var.set("")
        self.delta_var.set(f"{DEFAULT_DELTA:g}")
        self.tol_var.set(f"{DEFAULT_TOL:g}")
        self.max_iter_var.set(str(DEFAULT_MAX_ITER))
        self.example_var.set("")
        self.suggest_var.set("")
        self.refresh_preview()

    def read(self) -> SolveInputs:
        """Validate every field. Raises ParseError or InputError with a user-facing message."""
        derivative = self.derivative_var.get() if self.edit_derivative_var.get() else None
        func = parse_function(self.function_var.get(), derivative=derivative)
        method = self.method_var.get()
        x0_name, x_prev_name = ("b", "a") if method == "bisection" else ("x0", "x(-1)")
        x0 = _number(self.x0_var.get(), x0_name)
        x_prev = _number(self.x_prev_var.get(), x_prev_name) if method in NEEDS_X_PREV else None
        delta = DEFAULT_DELTA
        if method in NEEDS_DELTA:
            delta = _number(self.delta_var.get(), "δ")
            if delta <= 0:
                raise InputError("δ must be positive, e.g. 0.01.")
        tol = _number(self.tol_var.get(), "Tolerance")
        if tol < 0:
            raise InputError("Tolerance must be zero or positive.")
        try:
            max_iter = int(self.max_iter_var.get().strip())
        except ValueError:
            raise InputError("Max iterations must be a whole number.") from None
        if not 1 <= max_iter <= 10_000:
            raise InputError("Max iterations must be between 1 and 10000.")
        return SolveInputs(func, method, x0, x_prev, tol, max_iter, delta)
