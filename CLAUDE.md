# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A Tkinter desktop app that finds roots of f(x) = 0 with the open methods **Newton-Raphson** and **Secant**, plus **Modified Secant** and a **Bisection** baseline for comparison. It shows every iteration in a table, plots f(x) with tangent/secant lines, compares convergence, and exports CSV/PNG/PDF. The spec is `docs/PRD - Open Methods Root Finder.md`. All milestones (M0–M7) in `docs/milestones.md` are done. Record any new work there.

## Tooling

**Always use uv for this project.** Never use `pip`, `python -m venv`, `requirements.txt`, or bare `python`/`pytest`: add packages with `uv add` (`uv add --dev` for dev tools), remove them with `uv remove`, and run everything through `uv run`. This applies even where the PRD says `pip install -r requirements.txt` / `python main.py`.

The PRD assumes top-level `main.py`, `core/`, `gui/` and `utils/`. This repo instead uses a uv src layout (`uv_build`, `requires-python >=3.15`): everything lives under `src/methods_root_finder/`. SciPy (cross-check tests) and PyInstaller are dev-only dependencies.

```sh
uv run methods-root-finder                      # run the app (or: uv run python -m methods_root_finder)
uv run pytest                                   # all tests
uv run pytest tests/test_newton.py::test_cycling_does_not_converge   # single test
```

Manim animations live in `src/methods_root_finder/animation/` (Manim is a normal dependency, bundled into the exe):

```sh
uv run manim -ql src/methods_root_finder/animation/scenes.py NewtonRaphson   # quick low-quality render of one scene
uv run manim -qm -a src/methods_root_finder/animation/scenes.py         # every scene, 720p (copy to docs/videos/)
```

```sh
uv run methods-root-finder-video "cos x = x" -m newton secant --x0 1   # custom inputs -> videos/
```

`animation/problem.py` has no Manim import: `Problem` (the app's inputs), `solve`, and `fit_view`, which frames the axes (iterates are added until one would stretch the range 6×, then the scene draws an arrow off-screen; the narrowest view is `MIN_SPAN`). `base.py` has `RootScene`, `MethodScene` (title, table, steps, end banner; subclasses implement `row` and `draw_step`) and `ProblemScene`. `scenes.py` only holds renderable scenes: the failure demos are `NewtonRaphson` subclasses with another `problem`. `render.py` (`make_videos`) subclasses a scene with the user's `Problem` and renders it with `tempconfig`, one process per video, each with its own `media_dir` (parallel renders clash on Manim's shared text cache). Both the GUI's **Make Video** button (`App.make_video`: a worker thread, results passed back through a queue polled with `after`) and `cli.py` call it. Because the workers are processes, `main()` calls `multiprocessing.freeze_support()` first, and `--make-video` runs the CLI from the exe.

Scenes take all numbers from the real solvers. Labels use `Text` only (no `MathTex`/`Tex`, no axis `include_numbers`), because LaTeX is not installed. Base classes go in `animation/base.py`, since `manim -a` renders every `Scene` subclass defined in `scenes.py`. Functions passed to `axes.plot` must be plain closures, not bound methods: Manim deep-copies them, and a scene cannot be copied.

`tests/test_app.py` drives a real (withdrawn) Tk window and skips itself if no display is available. The exe build command is in the README. Its entry script is `packaging/run_app.py`, and its output goes to the git-ignored `build/` and `dist/`.

## Architecture

- **`core/` and `utils/` have no Tkinter imports**, so the math, formatting and export are tested without a window. The GUI only calls into them.
- `core/parser.py` first rewrites friendly notation with `normalize()` (x², √, |x|, sinx, `lhs = rhs`, ...), then turns the text into a `ParsedFunction` holding the SymPy `expr`/`dexpr`, scalar `f`/`df` and a vectorised `f_vec` for plotting. **Never `eval()` user input.** The parser checks characters against a whitelist, rejects `__` and attribute dots, then calls `parse_expr` with a closed namespace (`x` plus fixed math names, no builtins). To support a new function name, add it to `_NAMESPACE`. Scalar evaluation uses `lambdify(..., "math")` so domain errors raise `UndefinedError`, not NaN. `OverflowError` is passed on and counts as divergence.
- The solvers are `newton.py`, `secant.py`, `modified_secant.py` and `bisection.py`. They share the stopping rules and messages in `core/_common.py`. Solvers **never raise for numeric failures**: they return a `Result` with `converged=False` and the exact PRD §5.4 message, which the tests assert word for word. Only invalid parameters raise `ValueError`. `ParseError` is raised before solving, by the parser.
- Divergence = an iterate that is non-finite or larger than `DIVERGENCE_LIMIT` (1e100), or an overflow. Secant also reports divergence when f values become equal after the iterates have grown more than `RUNAWAY_FACTOR` (1e6) beyond the starting values. This happens, for example, when `atan` flattens to exactly π/2 in floating point.
- `Iteration` is the PRD §10 model plus `fx_prev`. Some methods reuse its fields:
  - Secant: `x_prev`/`fx_prev` hold x(i-1) and f(x(i-1)).
  - Bisection: `x_prev`, `x`, `fx_prev`, `fx` hold a, b, f(a), f(b), and `x_next` is the midpoint.
  - Modified Secant: `dfx` is the slope estimate.

  `error` is `None` when it is undefined (x(i+1) = 0, or Bisection's first step). The table shows it as "—". `Result.method` (e.g. `"Bisection"`) selects the table layout (`utils/formatting.py` `_LAYOUTS`), the plot style (`gui/plot_panel.py` `step_lines`, `METHOD_COLORS`) and the colour in the comparison chart, so a new method needs entries in those places.
- `core/analysis.py`:
  - `convergence_order`: estimated from the last three step sizes.
  - `find_sign_changes`: the auto-guess scan; it skips poles and undefined points.
  - `truncate`: produces a result as it looks after k steps.
- GUI: `gui/app.py` (`App`) is the only place that knows about every panel.
  - `run_methods` maps the method option (`newton`, `secant`, `modsecant`, `bisection`, `both`, `all`) to solver calls.
  - `solve()` runs it. `next_step()` runs the methods once, keeps the full results and reveals them with `truncate`, restarting when `SolveInputs.key()` changes. `toggle_play()` calls `next_step()` on a Tk `after` timer.
  - Every path ends in `_display()`, which refreshes the `TablePanel` (Iterations tab, one Treeview per method in `trees`), the `ComparePanel` (Comparison tab), the summary and the `PlotPanel`.
- Theme: `gui/theme.py` holds the active `Palette` (`LIGHT`/`DARK`) and restyles ttk with the `clam` theme. matplotlib figures are recoloured by `style_axes` after every draw, because `ax.clear()` resets the colours. New figures or Tk (non-ttk) widgets must call these helpers. `PlotPanel._recolor_icons` repaints the matplotlib toolbar icons using private toolbar attributes; it is wrapped in try/except so a matplotlib change only loses the icon colours.
- Export: `utils/export.py`. `write_csv` puts every method into one CSV, with the union of the methods' columns and full-precision floats. `write_report` writes the PDF: a summary page, the given figures, then table pages. The `App.export_*`/`save_plot` methods open a save dialog only when `path` is None, so tests pass a path. Save errors appear in the export status label and are not raised.
- Acceptance (PRD §14): roots match the PRD §12 table to 6 decimal places. Those cases are in `tests/test_newton.py` and `tests/test_secant.py`. Bisection's accuracy is tied to its tolerance, so it is tested separately.
