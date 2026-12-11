# Numerical Methods

A web app for a numerical methods course. It covers seven topics, each on its own page, and shows the working behind every answer: iteration tables, worked steps and plots.

1. **Interpolation:** Newton's divided difference and Lagrange
2. **Solving nonlinear equations:** Bisection
3. **Open methods:** Secant and Newton-Raphson (plus Modified Secant)
4. **Numerical integration:** the trapezoidal rule and Simpson's 1/3 rule
5. **Solving systems of linear equations:** Jacobi and Gauss-Seidel
6. **LU decomposition**
7. **Curve fitting:** a straight line, a polynomial, and the exponential and power models

Each method is written out step by step in plain Python in `src/methods_root_finder/core/`, one file per topic, so the code reads like the textbook. NumPy and SciPy do none of the methods' work.

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs the right Python and the packages for you. The same command works on Windows, macOS and Linux:

```
uv run main.py
```

Then open http://127.0.0.1:8002 (it should open in your browser by itself). Press Ctrl+C to stop.

This app always uses port 8002, so it can run next to my other web apps (the call center queue uses 8001). If 8002 is already taken, it says so and stops instead of opening the wrong page.

The web page is already built and saved in the repo, so you don't need Node.js to run it.

## Using the app

Pick a topic in the sidebar on the left. Every page works the same way: fill in the inputs on the left (or choose an **Example** to load a worked one from the textbook), press the button under them or **Enter**, and the answer, the working and a plot appear on the right. **Ctrl+L** clears the page. In a box with several lines, such as the matrix A, Enter starts a new line, so use **Ctrl+Enter** there. **Decimal places** above each table changes how many digits are shown. Switching topics keeps what you typed on each page. The theme switch at the bottom of the sidebar picks System, Light or Dark and is remembered.

Numbers in a list can be split by commas or spaces. A matrix is typed one row per line.

### 1. Interpolation

Enter the x and y values of the data points and the x to estimate. Choose **Newton's divided difference**, **Lagrange** or **Both (compare)**. Both methods build the same polynomial of degree n − 1 through the n points, so they give the same estimate.

- The cards show the estimate and the polynomial in each method's own form. The panel below shows it multiplied out and plots it through the points, with the estimate marked.
- **Newton's divided difference:** the divided difference table (the top entry of each column is a coefficient b0, b1, …) and the terms that add up to the estimate.
- **Lagrange:** each basis polynomial L(i)(x) at the chosen x and y(i)·L(i)(x). The L(i) always add up to 1.

### 2. Nonlinear equations: Bisection

Enter f(x) and an interval [a, b] where f(a) and f(b) have opposite signs. The method halves the interval each step and keeps the half that still holds the root. It shares the root-finding page described below, with the method fixed to Bisection.

### 3. Open methods: Secant and Newton-Raphson

1. Type a function in **f(x)**, or pick one from **Example**. The buttons under the box (x², √, |x|, sin, π, ...) insert at the cursor or wrap the selected text. An example fills in every input (method, starting values, interval, tolerance) so it works with all four methods. Every example converges with every method. When you type your own f(x), the app suggests settings for it: it finds the roots (widening the search to ±1000 if needed), tries round starting values around the root nearest 0, runs all four methods on them and fills in x0, x(-1) and max iterations so that every method converges. Press **Suggest settings** again for the next root. Values you typed yourself are never replaced. For a repeated root such as (x−1)², where f does not change sign, it says Bisection cannot be used (and switches Compare all to Both). A preview of the formula and the automatic derivative f'(x) appear below it. Tick **Edit** to type your own f'(x).
2. Choose a method and fill in its starting values:

   | Method | Needs |
   |---|---|
   | Newton-Raphson | x0 |
   | Secant | x(-1) and x0 |
   | Modified Secant | x0 and the perturbation fraction δ (default 0.01) |
   | Both (compare) | Newton-Raphson and Secant |
   | Compare all | all four methods, Bisection included (x(-1) doubles as a, x0 as b) |

3. Press **Solve** (or Enter). A card per method shows the root, f(root), number of iterations, final error and estimated order of convergence. The plot draws f(x) with every tangent, secant line or halving step; scroll to zoom, drag to move and double-click to fit. The **Iterations** tab has one table per method, with the last row highlighted. When a method converges, the digits of x(i+1) that already match the root are in full ink and the rest are greyed out, so you can watch the correct digits grow.
4. The **Comparison** tab lists the methods side by side and plots error against iteration on a log scale. On that chart Newton's quadratic convergence and Secant's superlinear convergence show up as differently steep lines. The table also counts function evaluations (Newton needs f and f′ each step, Secant only one new f), which is a fairer measure of cost than the run time. The **Discussion** tab explains the comparison in words: accuracy, number of iterations, efficiency and convergence for the current inputs. The PDF report includes it as a page.

**Watching a method work:** **Next step** adds one iteration at a time to the table and the plot. **Play** runs through the steps on a timer. Changing any input starts the steps from the beginning.

**Export:** **Export CSV** downloads every iteration at full precision. With several methods, all of them go into one file, with a `Method` column and blank cells where a column does not apply. For Bisection, the `x(i-1)` and `x(i)` columns hold a and b. **Save plot** downloads a PNG in the theme you are using. **Report PDF** downloads the inputs, the result summary, both charts and every iteration table.

**Shortcuts:** Enter = Solve, Ctrl+S = Export CSV, Ctrl+L = Clear.

#### Writing functions

Use `x` as the variable. These are allowed:

- `+ - * / **`; `^` also works as a power
- `2x` and `3(x+1)` are read as multiplication
- `sin cos tan asin acos atan` (also `arcsin` …), `sinh cosh tanh`, `exp log ln log10 sqrt abs`, and the constants `pi` and `e`

The app never passes your text to `eval()`. It first rejects any character outside the allowed set, along with `__` and attribute dots. Then SymPy parses it with only `x` and the names above available, and no Python built-ins.

#### Stopping rules and messages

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

### 4. Numerical integration

Enter f(x), the limits a and b and the number of panels n, then choose the **Trapezoidal rule**, **Simpson's 1/3 rule** or **Both (compare)**. The step is h = (b − a) / n.

- **Trapezoidal rule:** I ≈ (h/2)[f(x0) + 2f(x1) + … + 2f(x(n−1)) + f(xn)].
- **Simpson's 1/3 rule:** I ≈ (h/3)[f(x0) + 4f(x1) + 2f(x2) + … + 4f(x(n−1)) + f(xn)]. It needs an even n.

The plot shades the trapezoids or the parabolas each rule really adds up. The working table lists every x(i), f(x(i)), its weight and the weighted sum. When SymPy can work out the integral to high precision, the page shows it as the exact value and gives each rule's percent error against it.

### 5. Systems of linear equations: Jacobi and Gauss-Seidel

Enter the matrix A (one row per line), b, and optionally a starting guess x(0) (zeros if empty). Choose **Jacobi**, **Gauss-Seidel** or **Both (compare)**. Jacobi works out every new xᵢ from the previous guess only; Gauss-Seidel uses each new xᵢ as soon as it has it, so it usually needs fewer iterations.

The iteration table shows every x and its approximate relative error εᵢ = |(xᵢ new − xᵢ old) / xᵢ new| × 100 %. A method stops when every εᵢ is at most the tolerance (default 0.0001 %) or after the maximum number of iterations (default 100). The chart plots the largest error at each iteration on a log scale. If A is not diagonally dominant, the page says so, because then these methods may not converge. A zero on the diagonal or a diverging run is reported as a message.

### 6. LU decomposition

Enter A and b. Gauss elimination (without pivoting) turns A into the upper triangular U, and its multipliers m(ij) fill the lower triangular L, which has 1s on its diagonal, so A = LU. The page shows every elimination step, then L and U, then forward substitution Ly = b and back substitution Ux = y. A check gives the largest |Ax − b|. A zero pivot is reported as a message.

### 7. Curve fitting

Enter the x and y values and choose a model:

| Model | Equation | How it is fitted |
|---|---|---|
| Straight line | y = a0 + a1 x | least squares |
| Polynomial | y = a0 + a1 x + … + am xᵐ | least squares: the normal equations are solved with this app's LU decomposition |
| Exponential | y = a e^(bx) | ln y = ln a + b x is a straight line in x (needs y > 0) |
| Power | y = a x^b | log y = log a + b log x is a straight line in log x (needs x > 0 and y > 0) |

The page shows the equation, r² (coefficient of determination), r, the standard error s(y/x), St and Sr, the working table with its sums, the formulas for a1 and a0 with the numbers filled in (or the normal equations for a polynomial), and the fitted curve over the data.

## Development

```sh
uv run pytest                                    # all tests
uv run pytest tests/test_newton.py -k cycling    # a single test
```

The tests include every case in the PRD's test table, a cross-check against `scipy.optimize`, textbook answers for every new topic, and tests of the web API.

Code layout (`src/methods_root_finder/`):

- `core/`: the math, with no web code. The parser, the four root-finding methods, their examples and analysis helpers (convergence order, sign-change scan, step mode, suggested settings), and one file per new topic: `interpolation.py`, `integration.py`, `linear_systems.py`, `lu.py` and `curve_fitting.py`.
- `utils/`: number formatting, the comparison table, plot helpers and CSV/PNG/PDF export.
- `web/`: `server.py` is the FastAPI server (a JSON API plus the built page) and the root-finding endpoints, `inputs.py` reads and checks the root-finding form, and `topics.py` has the endpoints of the other topics. `web/static/` is the built page (made by `npm run build`, committed).

`main.py` at the top starts the server. `frontend/` is the page source: React, TypeScript and Vite. To change the page you need Node.js:

```sh
cd frontend
npm install
npm run dev      # live-reloading page on http://localhost:5173, keep `uv run main.py` running for the API
npm run build    # writes the finished page into src/methods_root_finder/web/static
```

The interface design follows the [unslop](https://github.com/heydamir/unslop) guidelines by Damir Sokolovsky (CC BY 4.0).

The original specification (the root-finding part) is in [`docs/PRD - Open Methods Root Finder.md`](docs/PRD%20-%20Open%20Methods%20Root%20Finder.md), and progress is tracked in [`docs/milestones.md`](docs/milestones.md).
