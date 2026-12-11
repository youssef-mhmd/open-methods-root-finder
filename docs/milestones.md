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

## M9: Manim animations

- [x] `animations/scenes.py`: ten scenes driven by the real solver results: Newton-Raphson, Secant, Modified Secant, Bisection, the three Newton failures (cycling, diverging, zero derivative), the Comparison chart, convergence order (correct digits per step) and the auto-guess sign-change scan
- [x] `animations/_base.py`: shared `RootScene` (axes on the left, iteration table on the right, end banner), the app's method colours, `Text`-only labels so no LaTeX is needed
- [x] Manim is the optional `anim` dependency group, so the app, tests and exe do not need it
- [x] Rendered 720p videos in `docs/videos/`, a GIF preview and a table of them in the README

**Done when:** `uv run --group anim manim -qm -a animations/scenes.py` renders every scene, and the numbers on screen match the app's Iterations table.

## M10: Videos from custom parameters

- [x] `animations/problem.py`: `Problem` (f(x), x0, x(-1)/a, δ, tolerance, max iterations, scan interval) and automatic axis fitting that ignores runaway iterates and poles
- [x] Scenes made generic: any function and inputs, including failures (off-screen arrow, flat tangent, no bracket), long runs (table capped at 12 rows, 8 drawn steps) and a `speed` setting
- [x] `animations/make_video.py`: command line with the app's inputs, missing guesses taken from the sign-change scan, parallel rendering, `--quality`, `--speed`, `--open`
- [x] `tests/test_animations.py`: framing, solver mapping, command-line handling, and one real render (skipped without Manim)

**Done when:** `make_video.py "cos x = x" --x0 1` gives a correct video in seconds, and bad input exits with the parser's hint.

## M11: Make Video inside the app

- [x] Animation code moved into the package (`methods_root_finder/animation/`); Manim is a normal dependency
- [x] `animation/render.py`: `make_videos` renders in parallel processes and reports each video as it finishes
- [x] **🎬 Make Video** button with a quality menu: uses the form's inputs (including an edited f'(x)), renders on a worker thread, shows progress, saves to `Videos/Open Methods Root Finder/<date time>/`, opens the result, and adds **📂 Open folder**
- [x] `methods-root-finder-video` command and `--make-video` in the exe; `multiprocessing.freeze_support()` so the exe's workers render instead of opening windows
- [x] Video titles show f(x) for equations ("cos x = x" → "cos x − (x)")
- [x] Exe bundles Manim (about 130 MB) and renders videos
- [x] Tests: a real render from the app window, input mapping, bad input, derivative override, titles

**Done when:** pressing Make Video in the app (and in the exe) produces the videos of the current inputs.

## M12: Course brief (Math 3) gaps

- [x] Checked the app against the Math 3 project brief (Open Methods topic: code, comparison, GUI)
- [x] `core/analysis.py`: `evaluations` (function evaluations per run) and `discuss`, a written comparison of accuracy, iterations, efficiency and convergence built from the real results
- [x] Comparison table: new "f evaluations" column
- [x] New **Discussion** tab and a Discussion page in the PDF report (when two or more methods ran)
- [x] Tests for the discussion, the evaluation counts, the tab and the report page count
- [x] Examples fill every input (method Compare all, x0, x(-1) as the bisection interval, δ, tolerance, max iterations). All eight examples converge with all four methods
- [x] `docs/Discussion Questions.pdf`: likely discussion questions with short answers

**Done when:** solving with Both or Compare all shows the written comparison in the Discussion tab and the PDF report.

## M13: Iteration limit and layout

- [x] Default max iterations 50 → 500: slow but valid cases (Modified Secant on repeated roots, Newton from a far start) now converge; fast runs still stop early
- [x] Result box tip when a method runs out of iterations
- [x] Input panel split into Function, Method and Parameters sections with aligned labels and even spacing; action buttons in equal-width columns
- [x] One-line formula preview (x³ − 2·x − 5) instead of SymPy's two-line pretty print; the typing hint shows while f(x) is empty
- [x] Result box is a scrollable read-only text, so the summary of four methods is never cut off
- [x] Plot legend moved outside the axes so it never covers the curve

**Done when:** the window shows every section without clipping at the default size, and custom functions that need more than 50 steps converge with the default settings.

## M14: Suggested settings for custom functions

- [x] `core/suggest.py`: `suggest_settings` scans for roots (widening to ±100 and ±1000), drops poles, orders roots by distance from 0, tries round off-centre intervals first, runs all four methods and keeps the first pair (x(-1), x0) on which they all converge to the root; repeated roots (no sign change) get Newton/Secant settings and a note that Bisection cannot be used
- [x] Typing a new f(x) fills the suggested settings automatically, unless the user typed the starting values; **Suggest settings** again moves to the next root
- [x] Tests: `tests/test_suggest.py` (16 typical functions: every method converges with the suggestion) and app tests for auto-fill, not overwriting user values, cycling roots and repeated roots

**Done when:** typing any function with a real root and pressing Solve with Compare all converges with every method, without editing the parameters.

## M15: Web app instead of the desktop window

- [x] `uv run main.py` starts a FastAPI server on http://127.0.0.1:8000 and opens the page in the browser; same command on Windows, macOS and Linux
- [x] New React + TypeScript + Vite page in `frontend/`, built into `src/methods_root_finder/web/static/` and committed, so running needs no Node.js
- [x] The page covers everything the Tk window did: examples, f(x) keypad, live preview, automatic or edited f'(x), auto-suggested settings, all six method options, Solve, Next step, Play, Clear, result cards, zoomable plot with the steps drawn on it, Iterations / Comparison / Discussion tabs, decimal places, CSV/PNG/PDF export, Make video with a Videos tab, Enter / Ctrl+S / Ctrl+L
- [x] Dark mode follows the system, with a remembered System / Light / Dark switch; saved plots use the theme on screen
- [x] Design follows the unslop guidelines (direction in `frontend/src/styles.css`); new touch: the digits of x(i+1) that already match the root are in full ink
- [x] `core/` math unchanged. Moved without Tk: `gui/plot_panel.py` helpers to `utils/plotting.py`, `gui/compare_panel.py` helpers to `utils/compare.py`, form reading and `run_methods` to `web/inputs.py`
- [x] Removed: `gui/`, `packaging/run_app.py` and the PyInstaller dev dependency, `tests/test_app.py` (Tk window), the desktop screenshots
- [x] Tests: `tests/test_web.py` drives the API (every method option, every example, step mode, errors, suggestions, exports, video jobs); `test_gui_logic.py` renamed to `test_table_and_plot.py`

**Done when:** `uv run main.py` opens the page, and solving every example with Compare all converges with every method.

## M16: Own port

- [x] The app runs on http://127.0.0.1:8002 (not 8000), so it can run at the same time as the user's other web apps (call-center-queue on 8001, census-income-ml on 8003)
- [x] If port 8002 is already in use, `uv run main.py` prints a message naming the port and stops, instead of opening the browser on another app

**Done when:** the root finder and the call center queue run side by side, each on its own address.

## M17: Seven course topics, no videos

- [x] Removed the Make video option: `animation/`, the `methods-root-finder-video` command, `docs/videos/`, the video endpoints and tab, `tests/test_animations.py` and the Manim dependency
- [x] New methods in `core/`, one file per topic, in plain step-by-step Python: `interpolation.py` (Newton's divided difference, Lagrange), `integration.py` (trapezoidal, Simpson's 1/3), `linear_systems.py` (Jacobi, Gauss-Seidel), `lu.py` (LU decomposition with forward and back substitution), `curve_fitting.py` (straight line, polynomial, exponential and power by linearization). Existing root-finding code unchanged
- [x] `web/topics.py`: one endpoint per topic, returning the answer and the working tables
- [x] The page is now "Numerical Methods" with a sidebar of the seven topics; Bisection and the open methods share the root-finding page. Each new page has examples from the textbook, a result, the working (tables, elimination steps, sums) and a plot where it helps (interpolating polynomial through the points, shaded trapezoids or parabolas, error per iteration, fitted curve over the data)
- [x] Tests against textbook answers for every new method, and API tests for every endpoint

**Done when:** every topic's examples give the textbook answers on the page, and `uv run pytest` passes.


## M18: Spacing and layout pass

- [x] One spacing scale for the whole page (`--s1` … `--s10`, 4px steps) plus `--gutter` and `--pad`, which shrink on smaller screens
- [x] More room between sections and inside cards, forms and tables; the form's sections and buttons separated by the same rule; readable line lengths for the page lead and the discussion
- [x] Field labels and inputs line up in the two- and three-column rows (a, b and n on one row on the integration page)
- [x] Layout steps down at 1200px (narrower form), 1040px (form above the results) and 900px (topics in a row at the top); charts fit screens down to 260px wide

**Done when:** every page reads with even spacing in light and dark mode on wide and narrow screens.
