# Milestones: Open Methods Root Finder

Built from PRD §13 (`docs/PRD - Open Methods Root Finder.md`), adapted to this repo's uv + `src/` layout. Paths are relative to `src/methods_root_finder/` unless they start with `tests/`. Tick items as they land.

## M0: Project setup

- [x] `uv add sympy numpy matplotlib`
- [x] `uv add --dev pytest`
- [x] Create the `core/`, `gui/` and `utils/` packages and the `tests/` folder
- [x] `main()` in `__init__.py` launches the app

**Done when:** `uv sync`, `uv run pytest` and `uv run methods-root-finder` all run without errors.

## M1: Core math

- [x] `core/result.py`: `Iteration` and `Result` dataclasses (PRD §10)
- [x] `core/parser.py`: text to SymPy expression (`^` → `**`), auto f'(x), optional user override of f'(x), `lambdify` to NumPy. No `eval()`
- [x] `core/newton.py`: Newton-Raphson with the PRD §5.3 stopping rules
- [x] `core/secant.py`: Secant with the same stopping rules
- [x] Failure detection with the exact PRD §5.4 messages: zero derivative, equal f values, divergence/NaN, max iterations, invalid function, x outside the domain
- [x] `tests/test_parser.py`, `tests/test_newton.py`, `tests/test_secant.py` covering every row of PRD §12

**Done when:** all PRD §12 cases pass with roots correct to 6 decimal places, and `core/` imports nothing from Tkinter.

## M2: Basic GUI

- [x] `gui/app.py`: main window, minimum size 1000 × 650, resizes cleanly
- [x] `gui/input_panel.py`: f(x) entry, live preview, read-only f'(x) with an Edit toggle, method selector (Newton / Secant / Both), x0, x(-1) (hidden for Newton), tolerance (0.0001 %), max iterations (50), Solve / Clear / Load Example
- [x] `gui/table_panel.py`: `ttk.Treeview` with a scrollbar, method-specific columns (PRD §6.2), adjustable decimal places (default 6), final row highlighted
- [x] Result summary: root, f(root), iterations, final error, status
- [x] Every failure shows a message and the app keeps running

**Done when:** a user can enter a function, press Solve, and see the table and summary for either method.

## M3: Plot

- [x] `gui/plot_panel.py`: f(x) around the root with the x-axis, root marked, matplotlib toolbar
- [x] Tangent lines for Newton, secant lines for Secant

**Done when:** the plot updates after each Solve and shows the lines for each iteration.

## M4: Comparison

- [x] Both tables in tabs (already done by `gui/table_panel.py`, which opens one tab per method that ran; the plot also draws both methods)
- [x] `gui/compare_panel.py`: a "Comparison" tab next to "Iterations", holding the summary row and the chart
- [x] Summary row: iterations, root, final error, time taken for each method
- [x] Convergence chart: error (log scale) against iteration, one line per method

**Done when:** "Both" mode runs both methods and shows the comparison and the chart.

## M5: Export

- [x] `utils/export.py`: iteration table to CSV
- [x] Save the plot as PNG

**Done when:** both exports produce correct files from the GUI.

## M6: Bonus

In PRD §7 priority order:

- [x] Step-by-step mode ("Next Step" button)
- [x] Animated tangent / secant lines: "▶ Play" runs step mode on a Tk timer (`after`) instead of `FuncAnimation`, so it shares the table, summary and plot updates with Next Step
- [x] Convergence order estimate (about 2 for Newton, about 1.618 for Secant)
- [x] Modified Secant method
- [x] Bisection baseline
- [x] Example library dropdown, including the failure cases (`core/examples.py`; the dropdown replaces the M2 "Load Example" button)
- [x] Auto-guess helper (scans an interval for sign changes)
- [x] Light / dark theme toggle
- [x] Keyboard shortcuts: Enter = Solve, Ctrl+S = Export CSV, Ctrl+L = Clear
- [x] Full PDF report (`PdfPages`)
- [x] Tests against `scipy.optimize` (`tests/test_scipy.py`; SciPy is a dev dependency)

## M7: Polish

- [x] README: install and run with uv, screenshots
- [x] Check every error message against PRD §5.4 (each one is asserted word for word in the tests; "undefined" gained a final period to match the others)
- [x] Standalone executable: PyInstaller build command in the README, entry script `packaging/run_app.py`; checked that the Windows exe opens and solves

**Done when:** a new user can install and run the app in under 2 minutes using the README (PRD §14).

## M8: Easier function input

- [x] `core/parser.py` `normalize()`: accepts notation as people write it: `x²`, `√x`, `|x|`, `×`/`÷`/`·`, `−`, `π`, glued names (`sinx`, `2xcosx`), `sin²x`, equations (`cos x = x` becomes `cos x - x`), and a leading `f(x) =` / `y =`. The whitelist and closed namespace still apply after it.
- [x] `ParseError.hint`: a specific reason (missing `)`, unknown name, unknown symbol, ...) shown live under f(x). `str(error)` stays the PRD §5.4 message.
- [x] Keypad under f(x) (x², xⁿ, √, |x|, eˣ, ln, sin, cos, tan, π, ( )): inserts at the cursor and wraps a selection
- [x] A one-line example hint under the keypad
- [x] `tests/test_examples.py`: every example with every method, checking the root (6 dp) or the exact failure message, and that `normalize()` leaves each example unchanged

**Done when:** a user can type `x² = cos x` or `3x^2 - 2x + 1` and solve it without knowing Python syntax.
