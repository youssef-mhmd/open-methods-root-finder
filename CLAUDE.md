# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A web app (FastAPI backend, React page) for a numerical methods course, titled "Numerical Methods" (the repo keeps its old name). The sidebar has seven topics: interpolation (Newton's divided difference, Lagrange), Bisection, the open methods (Newton-Raphson, Secant, Modified Secant), numerical integration (trapezoidal, Simpson's 1/3), iterative linear systems (Jacobi, Gauss-Seidel), LU decomposition and curve fitting (line, polynomial, exponential, power). The root-finding part shows every iteration, plots f(x) with tangent/secant lines, compares convergence and exports CSV/PNG/PDF. Its spec is `docs/PRD - Open Methods Root Finder.md`. All milestones in `docs/milestones.md` are done. Record any new work there.

## Tooling

**Always use uv for this project.** Never use `pip`, `python -m venv`, `requirements.txt`, or bare `python`/`pytest`: add packages with `uv add` (`uv add --dev` for dev tools), remove them with `uv remove`, and run everything through `uv run`. This applies even where the PRD says `pip install -r requirements.txt` / `python main.py`.

The PRD assumes top-level `main.py`, `core/`, `gui/` and `utils/`. This repo instead uses a uv src layout (`uv_build`, `requires-python >=3.15`): everything lives under `src/methods_root_finder/`, and the desktop `gui/` was replaced by `web/` (M15). SciPy (cross-check tests) and httpx2 (FastAPI's test client) are dev-only dependencies.

```sh
uv run main.py                                  # run the web app on http://127.0.0.1:8002 (or: uv run methods-root-finder)
uv run pytest                                   # all tests
uv run pytest tests/test_newton.py::test_cycling_does_not_converge   # single test
```

`tests/test_web.py` (root finding) and `tests/test_topics_web.py` (the other topics) drive the JSON API with FastAPI's `TestClient` (no server or browser). Each new core module has its own test file checked against textbook answers.

The page source is `frontend/` (React + TypeScript + Vite). `App.tsx` is the shell (topic sidebar, hash routes like `#/lu`; a page stays mounted once opened so it keeps its state). `pages/` has one component per topic; Bisection and Open methods share `pages/RootFinder.tsx` (`variant`). `components/Page.tsx` holds the shared pieces (`useCalc` for one request's result/error/decimals, `useShortcuts` which only listens on the active page, tables, matrices), and `components/XYChart.tsx` draws the topic plots. `npm run build` writes it into `src/methods_root_finder/web/static/`, which is committed so running the app needs no Node.js. Rebuild and commit it after any frontend change. The design follows the unslop guidelines; the direction comment at the top of `frontend/src/styles.css` and its CSS variables (light and dark, method colours `--m-*`) are the source of truth for colours.

## Architecture

- **`core/` and `utils/` have no web code**, so the math, formatting and export are tested on their own. `web/` only calls into them.
- `core/parser.py` first rewrites friendly notation with `normalize()` (x², √, |x|, sinx, `lhs = rhs`, ...), then turns the text into a `ParsedFunction` holding the SymPy `expr`/`dexpr`, scalar `f`/`df` and a vectorised `f_vec` for plotting. **Never `eval()` user input.** The parser checks characters against a whitelist, rejects `__` and attribute dots, then calls `parse_expr` with a closed namespace (`x` plus fixed math names, no builtins). To support a new function name, add it to `_NAMESPACE`. Scalar evaluation uses `lambdify(..., "math")` so domain errors raise `UndefinedError`, not NaN. `OverflowError` is passed on and counts as divergence.
- The solvers are `newton.py`, `secant.py`, `modified_secant.py` and `bisection.py`. They share the stopping rules and messages in `core/_common.py`. Solvers **never raise for numeric failures**: they return a `Result` with `converged=False` and the exact PRD §5.4 message, which the tests assert word for word. Only invalid parameters raise `ValueError`. `ParseError` is raised before solving, by the parser.
- Divergence = an iterate that is non-finite or larger than `DIVERGENCE_LIMIT` (1e100), or an overflow. Secant also reports divergence when f values become equal after the iterates have grown more than `RUNAWAY_FACTOR` (1e6) beyond the starting values. This happens, for example, when `atan` flattens to exactly π/2 in floating point.
- `Iteration` is the PRD §10 model plus `fx_prev`. Some methods reuse its fields:
  - Secant: `x_prev`/`fx_prev` hold x(i-1) and f(x(i-1)).
  - Bisection: `x_prev`, `x`, `fx_prev`, `fx` hold a, b, f(a), f(b), and `x_next` is the midpoint.
  - Modified Secant: `dfx` is the slope estimate.

  `error` is `None` when it is undefined (x(i+1) = 0, or Bisection's first step). The table shows it as "—". `Result.method` (e.g. `"Bisection"`) selects the table layout (`utils/formatting.py` `_LAYOUTS`), the plot style (`utils/plotting.py` `step_lines`, `METHOD_COLORS`) and the colour on the page (`frontend/src/chart.ts` `METHOD_KEY`, CSS `--m-*`), so a new method needs entries in those places.
- `core/analysis.py`:
  - `convergence_order`: estimated from the last three step sizes.
  - `find_sign_changes`: the auto-guess scan; it skips poles and undefined points.
  - `truncate`: produces a result as it looks after k steps.
- Web: `web/inputs.py` reads the form strings (`read` -> `SolveInputs`, same messages as the old desktop form), `run_methods` maps the method option (`newton`, `secant`, `modsecant`, `bisection`, `both`, `all`) to solver calls, and `summary` builds each method's result card. `web/server.py` has the endpoints: `/api/meta`, `/api/parse` (preview and automatic f'(x)), `/api/suggest`, `/api/solve` (results, comparison, discussion, plot data; `steps` reveals the first k iterations with `truncate` for Next step and Play), `/api/sample` (the curve after zoom or pan), `/api/export/csv|png|pdf` (downloads). The page keeps no results of its own: every change (step, decimal places) asks `/api/solve` again.
- Plots and theme: the page draws its own SVG charts (`frontend/src/components/`). `utils/plotting.py` makes the matplotlib figures for the PNG and PDF exports, in `LIGHT` or `DARK` colours to match the page.
- Export: `utils/export.py`. `write_csv` puts every method into one CSV, with the union of the methods' columns and full-precision floats. `write_report` writes the PDF: a summary page, the given figures, then table pages. The server writes them to a temporary file and returns it as a download.
- Acceptance (PRD §14): roots match the PRD §12 table to 6 decimal places. Those cases are in `tests/test_newton.py` and `tests/test_secant.py`. Bisection's accuracy is tied to its tolerance, so it is tested separately.
- Course topics (each in plain Python with loops, commented step by step like the textbook; **no NumPy/SciPy solver does the method**, so a student can read and explain it):
  - `core/interpolation.py`: `divided_difference_table`, `newton_interpolate`, `lagrange_basis`, `lagrange_interpolate`.
  - `core/integration.py`: composite `trapezoidal` and `simpson` (1/3, even n); both return the nodes, weights and weighted sum for the working table.
  - `core/linear_systems.py`: `jacobi` and `gauss_seidel` share `_iterate`; stop when every approximate relative error (%) is at most the tolerance. Like the root solvers they return a result with a message instead of raising for numeric failures (divergence, not converged, plus a tip when A is not diagonally dominant); a zero on the diagonal raises `ValueError`.
  - `core/lu.py`: Doolittle LU from Gauss elimination without pivoting (`lu_decompose` records each elimination step), `forward_substitution`, `back_substitution`, `lu_solve`.
  - `core/curve_fitting.py`: `fit_line` (least squares sums), `linear_fit`, `polynomial_fit` (normal equations solved with `lu_solve`), `exponential_fit` (ln y) and `power_fit` (log10 x and y) by linearization, r² and s(y/x).
  - `web/topics.py` (an `APIRouter` included by `server.py`): `/api/interpolate`, `/api/integrate`, `/api/linear-system`, `/api/lu`, `/api/fit`. Each reads the form text, calls `core/`, and returns numbers plus ready-made table rows formatted to the chosen decimals. Input errors and `ValueError` from `core/` become HTTP 400 with the message, which the page shows.
