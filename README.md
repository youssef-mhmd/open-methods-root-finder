# Open Methods Root Finder

A desktop app that finds a root of f(x) = 0 with the **Newton-Raphson** and **Secant** open methods. It shows every iteration in a table, draws the tangent or secant lines on a plot of f(x), and compares how fast the methods converge. Modified Secant and Bisection are also included for comparison.

![Newton-Raphson and Secant on x³ − 2x − 5](docs/screenshots/newton-vs-secant.png)

## Install and run

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). uv downloads the right Python version and the dependencies for you.

```sh
uv sync                      # one-time: create the environment
uv run methods-root-finder   # start the app
```

Tkinter comes with the standard Windows and macOS Python builds that uv installs. On Linux, if Tk is missing, install your distribution's `python3-tk` package.

## Using the app

1. Type a function in **f(x)**, or pick one from **Example**. A preview of the formula and the automatic derivative f'(x) appear below it. Tick **Edit** to type your own f'(x).
2. Choose a method and fill in its starting values:

   | Method | Needs |
   |---|---|
   | Newton-Raphson | x0 |
   | Secant | x(-1) and x0 |
   | Modified Secant | x0 and the perturbation fraction δ (default 0.01) |
   | Bisection | an interval [a, b] where f changes sign |
   | Both (compare) | Newton-Raphson and Secant |
   | Compare all | all four methods (x(-1) doubles as a, x0 as b) |

3. Press **Solve** (or Enter). The **Iterations** tab has one table per method, with the last row highlighted. The **Result** box shows the root, f(root), number of iterations, final error and estimated order of convergence.
4. The **Comparison** tab lists the methods side by side and plots error against iteration on a log scale. On that chart Newton's quadratic convergence and Secant's superlinear convergence show up as differently steep lines.

![All four methods on exp(−x) − x](docs/screenshots/compare-all.png)

**Not sure where to start?** Enter a range under **Scan … to …** and press **Suggest guesses**. The app looks for sign changes of f in that range and fills x(-1) and x0 with the first one it finds.

**Watching a method work:** **Next Step** adds one iteration at a time to the table and the plot. **▶ Play** runs through the steps on a timer. Changing any input starts the steps from the beginning.

![Step mode in dark theme: Newton cycling between 0 and 1](docs/screenshots/dark-step-mode.png)

**Export:** **Export CSV** saves every iteration at full precision. With several methods, all of them go into one file, with a `Method` column and blank cells where a column does not apply. For Bisection, the `x(i-1)` and `x(i)` columns hold a and b. **Save Plot** writes a PNG. **Report PDF** writes the inputs, the result summary, both charts and every iteration table.

**Shortcuts:** Enter = Solve, Ctrl+S = Export CSV, Ctrl+L = Clear. **Dark mode** is in the top right corner.

### Writing functions

Use `x` as the variable. These are allowed:

- `+ - * / **`; `^` also works as a power
- `2x` and `3(x+1)` are read as multiplication
- `sin cos tan asin acos atan` (also `arcsin` …), `sinh cosh tanh`, `exp log ln log10 sqrt abs`, and the constants `pi` and `e`

The app never passes your text to `eval()`. It first rejects any character outside the allowed set, along with `__` and attribute dots. Then SymPy parses it with only `x` and the names above available, and no Python built-ins.

### Stopping rules and messages

A method stops when the approximate relative error |(x_new − x_old) / x_new| × 100 is at most the tolerance (default 0.0001 %), when |f(x)| < 1e-12, or after the maximum number of iterations (default 50). Problems are reported instead of crashing the app:

| Situation | Message |
|---|---|
| f'(x) = 0 (Newton) | Derivative is zero at x = … Try a different initial guess. |
| f(x(i-1)) = f(x(i)) (Secant) | Division by zero: f values are equal. Change the initial guesses. |
| Iterates grow without bound or become NaN | Method is diverging. |
| Maximum iterations reached | Did not converge in N iterations. |
| Function text not understood | Could not read the function. Example: x**3 - 2*x - 5 |
| x outside the domain, e.g. log of a negative | f(x) is undefined at x = … |
| Bisection interval without a sign change | f(a) and f(b) must have opposite signs. Choose an interval around the root. |

The **order of convergence** p ≈ ln(e(i+1)/e(i)) / ln(e(i)/e(i-1)) is estimated from the last three step sizes. Expect about 2 for Newton, about 1.6 for Secant and 1 for Bisection. Very short runs give rough estimates.

## Development

```sh
uv run pytest                                    # all tests (the GUI tests open a hidden Tk window)
uv run pytest tests/test_newton.py -k cycling    # a single test
```

The tests include every case in the PRD's test table, plus a cross-check against `scipy.optimize`.

Code layout (`src/methods_root_finder/`):

- `core/`: the math, with no GUI code. Contains the parser, the four methods, the examples, and the analysis helpers (convergence order, sign-change scan, step mode).
- `gui/`: the Tkinter window: input panel, plot, tables, comparison, theme.
- `utils/`: number formatting and CSV/PNG/PDF export.

The full specification is in [`docs/PRD - Open Methods Root Finder.md`](docs/PRD%20-%20Open%20Methods%20Root%20Finder.md), and progress is tracked in [`docs/milestones.md`](docs/milestones.md).

### Standalone executable

```sh
uv run pyinstaller --noconfirm --clean --onefile --windowed --name OpenMethodsRootFinder \
    --distpath dist --workpath build --specpath build \
    --exclude-module scipy --exclude-module pytest packaging/run_app.py
```

This writes `dist/OpenMethodsRootFinder.exe` (about 55 MB on Windows), which runs without Python installed. Build on each operating system you want to support: PyInstaller does not cross-compile.
