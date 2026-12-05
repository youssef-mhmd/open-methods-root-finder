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

1. Type a function in **f(x)**, or pick one from **Example**. An example fills in every input (method, starting values, interval, tolerance) so it works with all four methods. Every example converges with every method. When you type your own f(x), the app suggests settings for it: it finds the roots (widening the search to ±1000 if needed), tries round starting values around the root nearest 0, runs all four methods on them and fills in x0, x(-1) and max iterations so that every method converges. Press **Suggest settings** again for the next root. Values you typed yourself are never replaced. For a repeated root such as (x−1)², where f does not change sign, it says Bisection cannot be used and switches to Both (compare). A preview of the formula and the automatic derivative f'(x) appear below it. Tick **Edit** to type your own f'(x).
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
4. The **Comparison** tab lists the methods side by side and plots error against iteration on a log scale. On that chart Newton's quadratic convergence and Secant's superlinear convergence show up as differently steep lines. The table also counts function evaluations (Newton needs f and f′ each step, Secant only one new f), which is a fairer measure of cost than the run time. The **Discussion** tab explains the comparison in words: accuracy, number of iterations, efficiency and convergence for the current inputs. The PDF report includes it as a page.

![All four methods on exp(−x) − x](docs/screenshots/compare-all.png)

**Not sure where to start?** Enter a range under **Scan … to …** and press **Suggest guesses**. The app looks for sign changes of f in that range and fills x(-1) and x0 with the first one it finds.

**Watching a method work:** **Next Step** adds one iteration at a time to the table and the plot. **▶ Play** runs through the steps on a timer. Changing any input starts the steps from the beginning.

![Step mode in dark theme: Newton cycling between 0 and 1](docs/screenshots/dark-step-mode.png)

**Export:** **Export CSV** saves every iteration at full precision. With several methods, all of them go into one file, with a `Method` column and blank cells where a column does not apply. For Bisection, the `x(i-1)` and `x(i)` columns hold a and b. **Save Plot** writes a PNG. **Report PDF** writes the inputs, the result summary, both charts and every iteration table.

**Make a video:** **🎬 Make Video** turns the current inputs into a Manim animation of the method: tangents or secant lines, the iteration table filling in, and the result or failure message. Pick **Fast (480p)**, **Medium (720p)** or **High (1080p)** next to it. The window stays usable while it renders (about 7 s at 480p). The videos are saved under `Videos/Open Methods Root Finder/<date time>/` and open when ready; **📂 Open folder** shows them. **Both** makes Newton, Secant and a comparison video, and **Compare all** makes one per method plus the comparison and convergence-order videos.

**Shortcuts:** Enter = Solve, Ctrl+S = Export CSV, Ctrl+L = Clear. **Dark mode** is in the top right corner.

### Writing functions

Use `x` as the variable. These are allowed:

- `+ - * / **`; `^` also works as a power
- `2x` and `3(x+1)` are read as multiplication
- `sin cos tan asin acos atan` (also `arcsin` …), `sinh cosh tanh`, `exp log ln log10 sqrt abs`, and the constants `pi` and `e`

The app never passes your text to `eval()`. It first rejects any character outside the allowed set, along with `__` and attribute dots. Then SymPy parses it with only `x` and the names above available, and no Python built-ins.

### Stopping rules and messages

A method stops when the approximate relative error |(x_new − x_old) / x_new| × 100 is at most the tolerance (default 0.0001 %), when |f(x)| < 1e-12, or after the maximum number of iterations (default 500; if a method runs out, the Result box suggests what to change). Problems are reported instead of crashing the app:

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

## Animations

Manim videos of what the app does, in [`docs/videos/`](docs/videos/). They use the app's own solvers, so every point, line and number in them matches the Iterations table.

![Newton-Raphson animation](docs/videos/newton-raphson.gif)

| Video | What it shows |
|---|---|
| [Newton-Raphson](docs/videos/NewtonRaphson.mp4) | The tangent at each x(i) meets the x axis at x(i+1). The iteration table fills in as it goes. |
| [Secant](docs/videos/Secant.mp4) | The line through the last two points replaces the tangent. |
| [Modified Secant](docs/videos/ModifiedSecant.mp4) | The slope comes from a small step δ·x. |
| [Bisection](docs/videos/Bisection.mp4) | [a, b] halves every step, keeping the side where f changes sign. |
| [Newton cycles](docs/videos/NewtonCycles.mp4) | x³ − 2x + 2 from x0 = 0 bounces between 0 and 1 forever. |
| [Newton diverges](docs/videos/NewtonDiverges.mp4) | atan(x) from x0 = 1.5: each tangent overshoots further. |
| [Zero derivative](docs/videos/ZeroDerivative.mp4) | x² − 4 at x0 = 0: the tangent is flat and never meets the axis. |
| [Comparison](docs/videos/Comparison.mp4) | Error per iteration for all four methods, as in the Comparison tab. |
| [Convergence order](docs/videos/ConvergenceOrder.mp4) | Correct digits per step: Newton doubles them, Secant grows by about 1.6×. |
| [Auto-guess](docs/videos/AutoGuess.mp4) | The "Suggest guesses" scan sweeping for sign changes. |

### Make videos of your own function

The **🎬 Make Video** button does this from the app. The same renderer is also a command, with the same inputs:

```sh
uv run methods-root-finder-video "cos x = x" --x0 1
uv run methods-root-finder-video "x³ − 2x − 5" -m newton secant --x0 3 --x1 1
uv run methods-root-finder-video "e^-x - x" -m all --quality high --open
```

The exe accepts the same options after `--make-video`, e.g. `OpenMethodsRootFinder.exe --make-video "cos x = x" --x0 1`.

| Option | Meaning | Default |
|---|---|---|
| `"f(x)"` | the function, typed as in the app (`x²`, `√x`, `\|x\|`, `sin x`, `cos x = x`, ...) | required |
| `-m`, `--method` | one or more of `newton`, `secant`, `modsecant`, `bisection`, `compare`, `order`, `autoguess`, or `all` | `newton` |
| `--x0` | x0 (b for Bisection) | first sign change in `--scan` |
| `--x1` | x(-1) for Secant, a for Bisection | first sign change in `--scan` |
| `--derivative` | f'(x) to use instead of the automatic one | automatic |
| `--delta`, `--tol`, `--max-iter` | Modified Secant δ, tolerance in %, iteration limit | as in the app |
| `--scan FROM TO` | interval for the auto-guess scan and for missing guesses | `-10 10` |
| `-q`, `--quality` | `low` 480p, `medium` 720p, `high` 1080p | `low` |
| `--speed` | playback speed (1 = the demo pace) | `1.5` |
| `-o`, `--out` | output folder | `videos` |
| `--open` | open the videos when they are done | off |

The axes fit your function, the starting values and the steps automatically. A method that runs away gets an arrow to the off-screen value, and failures end with the app's own message. Several methods render in parallel. On a typical PC one low-quality video takes about 7 s, and all seven about 11 s.

The demo videos above can be re-rendered with `uv run manim -qm -a src/methods_root_finder/animation/scenes.py` (written to the git-ignored `media/`). No LaTeX is needed.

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

`animation/` holds the Manim code: `problem.py` (inputs and axis fitting, no Manim), `base.py` (shared scene layout), `scenes.py` (one class per video), `render.py` (parallel rendering, used by the app's button) and `cli.py` (the `methods-root-finder-video` command).

The full specification is in [`docs/PRD - Open Methods Root Finder.md`](docs/PRD%20-%20Open%20Methods%20Root%20Finder.md), and progress is tracked in [`docs/milestones.md`](docs/milestones.md).

### Standalone executable

```sh
uv run pyinstaller --noconfirm --clean --onefile --windowed --name OpenMethodsRootFinder \
    --distpath dist --workpath build --specpath build \
    --collect-all manim --collect-all manimpango --collect-all cairo --collect-all av \
    --collect-all pathops --collect-all moderngl --collect-all glcontext \
    --collect-all mapbox_earcut --collect-all screeninfo \
    --exclude-module scipy --exclude-module pytest packaging/run_app.py
```

This writes `dist/OpenMethodsRootFinder.exe` (about 130 MB on Windows, Manim included so **Make Video** works), which runs without Python installed. Build on each operating system you want to support: PyInstaller does not cross-compile.
