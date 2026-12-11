# Open Methods Root Finder

A web app that finds a root of f(x) = 0 with the **Newton-Raphson** and **Secant** open methods. It shows every iteration in a table, draws the tangent or secant lines on a plot of f(x), and compares how fast the methods converge. Modified Secant and Bisection are also included for comparison.

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs the right Python and the packages for you. The same command works on Windows, macOS and Linux:

```
uv run main.py
```

Then open http://127.0.0.1:8002 (it should open in your browser by itself). Press Ctrl+C to stop.

This app always uses port 8002, so it can run next to my other web apps (the call center queue uses 8001). If 8002 is already taken, it says so and stops instead of opening the wrong page.

The web page is already built and saved in the repo, so you don't need Node.js to run it.

On Linux, the first run builds the Manim text library from source. If it stops with a `pangocairo` error, install the build packages once (Debian/Ubuntu: `sudo apt install libpango1.0-dev libcairo2-dev pkg-config`) and run the command again. Windows and macOS need nothing extra.

## Using the app

1. Type a function in **f(x)**, or pick one from **Example**. The buttons under the box (x², √, |x|, sin, π, ...) insert at the cursor or wrap the selected text. An example fills in every input (method, starting values, interval, tolerance) so it works with all four methods. Every example converges with every method. When you type your own f(x), the app suggests settings for it: it finds the roots (widening the search to ±1000 if needed), tries round starting values around the root nearest 0, runs all four methods on them and fills in x0, x(-1) and max iterations so that every method converges. Press **Suggest settings** again for the next root. Values you typed yourself are never replaced. For a repeated root such as (x−1)², where f does not change sign, it says Bisection cannot be used and switches to Both (compare). A preview of the formula and the automatic derivative f'(x) appear below it. Tick **Edit** to type your own f'(x).
2. Choose a method and fill in its starting values:

   | Method | Needs |
   |---|---|
   | Newton-Raphson | x0 |
   | Secant | x(-1) and x0 |
   | Modified Secant | x0 and the perturbation fraction δ (default 0.01) |
   | Bisection | an interval [a, b] where f changes sign |
   | Both (compare) | Newton-Raphson and Secant |
   | Compare all | all four methods (x(-1) doubles as a, x0 as b) |

3. Press **Solve** (or Enter). A card per method shows the root, f(root), number of iterations, final error and estimated order of convergence. The plot draws f(x) with every tangent, secant line or halving step; scroll to zoom, drag to move and double-click to fit. The **Iterations** tab has one table per method, with the last row highlighted. When a method converges, the digits of x(i+1) that already match the root are in full ink and the rest are greyed out, so you can watch the correct digits grow.
4. The **Comparison** tab lists the methods side by side and plots error against iteration on a log scale. On that chart Newton's quadratic convergence and Secant's superlinear convergence show up as differently steep lines. The table also counts function evaluations (Newton needs f and f′ each step, Secant only one new f), which is a fairer measure of cost than the run time. The **Discussion** tab explains the comparison in words: accuracy, number of iterations, efficiency and convergence for the current inputs. The PDF report includes it as a page.

**Watching a method work:** **Next step** adds one iteration at a time to the table and the plot. **Play** runs through the steps on a timer. Changing any input starts the steps from the beginning.

**Export:** **Export CSV** downloads every iteration at full precision. With several methods, all of them go into one file, with a `Method` column and blank cells where a column does not apply. For Bisection, the `x(i-1)` and `x(i)` columns hold a and b. **Save plot** downloads a PNG in the theme you are using. **Report PDF** downloads the inputs, the result summary, both charts and every iteration table.

**Make a video:** **Make video** turns the current inputs into a Manim animation of the method: tangents or secant lines, the iteration table filling in, and the result or failure message. Pick **Fast (480p)**, **Medium (720p)** or **High (1080p)** next to it. The page stays usable while it renders (a few seconds at 480p). The videos are saved under `Videos/Open Methods Root Finder/<date time>/` and play in a **Videos** tab; **Open folder** shows them on your computer. **Both** makes Newton, Secant and a comparison video, and **Compare all** makes one per method plus the comparison and convergence-order videos.

**Shortcuts:** Enter = Solve, Ctrl+S = Export CSV, Ctrl+L = Clear. The theme switch in the top right picks System, Light or Dark and is remembered. System follows your computer's setting.

### Writing functions

Use `x` as the variable. These are allowed:

- `+ - * / **`; `^` also works as a power
- `2x` and `3(x+1)` are read as multiplication
- `sin cos tan asin acos atan` (also `arcsin` …), `sinh cosh tanh`, `exp log ln log10 sqrt abs`, and the constants `pi` and `e`

The app never passes your text to `eval()`. It first rejects any character outside the allowed set, along with `__` and attribute dots. Then SymPy parses it with only `x` and the names above available, and no Python built-ins.

### Stopping rules and messages

A method stops when the approximate relative error |(x_new − x_old) / x_new| × 100 is at most the tolerance (default 0.0001 %), when |f(x)| < 1e-12, or after the maximum number of iterations (default 500; if a method runs out, its card suggests what to change). Problems are reported instead of crashing the app:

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
| [Auto-guess](docs/videos/AutoGuess.mp4) | The sign-change scan behind **Suggest settings**. |

### Make videos of your own function

The **Make video** button does this from the app. The same renderer is also a command, with the same inputs:

```sh
uv run methods-root-finder-video "cos x = x" --x0 1
uv run methods-root-finder-video "x³ − 2x − 5" -m newton secant --x0 3 --x1 1
uv run methods-root-finder-video "e^-x - x" -m all --quality high --open
```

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
uv run pytest                                    # all tests
uv run pytest tests/test_newton.py -k cycling    # a single test
```

The tests include every case in the PRD's test table, a cross-check against `scipy.optimize`, and tests of the web API.

Code layout (`src/methods_root_finder/`):

- `core/`: the math, with no web or GUI code. Contains the parser, the four methods, the examples, and the analysis helpers (convergence order, sign-change scan, step mode, suggested settings).
- `utils/`: number formatting, the comparison table, plot helpers and CSV/PNG/PDF export.
- `web/`: `server.py` is the FastAPI server (a JSON API plus the built page), `inputs.py` reads and checks the form. `web/static/` is the built page (made by `npm run build`, committed).
- `animation/`: the Manim code: `problem.py` (inputs and axis fitting, no Manim), `base.py` (shared scene layout), `scenes.py` (one class per video), `render.py` (parallel rendering, used by the Make video button) and `cli.py` (the `methods-root-finder-video` command).

`main.py` at the top starts the server. `frontend/` is the page source: React, TypeScript and Vite. To change the page you need Node.js:

```sh
cd frontend
npm install
npm run dev      # live-reloading page on http://localhost:5173, keep `uv run main.py` running for the API
npm run build    # writes the finished page into src/methods_root_finder/web/static
```

The interface design follows the [unslop](https://github.com/heydamir/unslop) guidelines by Damir Sokolovsky (CC BY 4.0).

The full specification is in [`docs/PRD - Open Methods Root Finder.md`](docs/PRD%20-%20Open%20Methods%20Root%20Finder.md), and progress is tracked in [`docs/milestones.md`](docs/milestones.md).
