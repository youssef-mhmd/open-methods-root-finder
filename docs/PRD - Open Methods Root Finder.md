# PRD: Open Methods Root Finder (Project 5)

## 1. Overview

A desktop application that finds the roots of a non-linear equation f(x) = 0 using two open methods from numerical analysis:

- Newton-Raphson
- Secant

The user enters a function and starting values, picks a method (or both), and the app shows every iteration in a table, plots the function and the steps, and compares how fast each method converges.

## 2. Recommended Language and Stack

**Language: Python 3.10+**

| Part | Choice | Why |
|---|---|---|
| GUI | Tkinter + ttk | Built into Python, no extra install, works on Windows, Linux and macOS |
| Plotting | matplotlib (embedded with `FigureCanvasTkAgg`) | Standard plotting library, embeds directly into Tkinter |
| Math parsing and derivatives | SymPy | Parses the user's text safely and computes f'(x) automatically for Newton-Raphson |
| Fast evaluation | NumPy (via `sympy.lambdify`) | Turns the parsed expression into a fast numeric function |
| Export | `csv` module (built-in), matplotlib `savefig` | No extra dependencies |
| Tests | `pytest` | Simple unit tests for the numeric core |
| Packaging (bonus) | PyInstaller | Builds a single `.exe` / binary so it runs without Python installed |

Why Python over alternatives: it matches the course and team skills, SymPy removes the hardest part (derivatives and safe parsing), and Tkinter means the GUI runs out of the box with one command: `pip install -r requirements.txt` then `python main.py`.

## 3. Goals

- Correctly implement Newton-Raphson and Secant methods.
- Give a clear, easy GUI that a classmate or instructor can use without reading code.
- Show the math, not only the answer: every iteration, the error, and a graph.
- Let the user compare the two methods side by side.

### Non-goals

- Systems of equations (multi-variable Newton).
- Complex roots.
- Bracketing methods as a core feature (Bisection / False Position may be added only as a bonus comparison).

## 4. Users

- The student team presenting the project.
- The instructor grading it.
- Classmates using it to check homework answers.

## 5. The Methods

### 5.1 Newton-Raphson

Formula:

```
x(i+1) = x(i) - f(x(i)) / f'(x(i))
```

Inputs: f(x), initial guess x0, tolerance, max iterations.
Derivative: computed automatically with SymPy. The user can also type f'(x) by hand to override it.

### 5.2 Secant

Formula:

```
x(i+1) = x(i) - f(x(i)) * (x(i-1) - x(i)) / (f(x(i-1)) - f(x(i)))
```

Inputs: f(x), two initial guesses x(-1) and x0, tolerance, max iterations.
No derivative needed.

### 5.3 Stopping Rules

Stop when any of these is true:

1. Approximate relative error `|(x_new - x_old) / x_new| * 100 <= tolerance (%)`
2. `|f(x_new)|` is below a small threshold (default 1e-12)
3. Max iterations reached (report "did not converge")

### 5.4 Failure Detection

The app must catch these cases and show a clear message instead of crashing:

| Case | Message |
|---|---|
| f'(x) = 0 in Newton-Raphson | "Derivative is zero at x = ... Try a different initial guess." |
| f(x(i-1)) = f(x(i)) in Secant | "Division by zero: f values are equal. Change the initial guesses." |
| Values grow to infinity or NaN | "Method is diverging." |
| Max iterations reached | "Did not converge in N iterations." |
| Invalid function text | "Could not read the function. Example: x**3 - 2*x - 5" |
| x0 outside function domain (e.g. log of negative) | "f(x) is undefined at x = ..." |

## 6. Functional Requirements

### 6.1 Input Panel

- Text box for f(x). Accepts normal math: `x**3 - 2*x - 5`, `exp(-x) - x`, `cos(x) - x`, `x^2 - 4` (convert `^` to `**`).
- Live preview of the function rendered as math text (using SymPy's pretty print or LaTeX in matplotlib).
- Shows the auto-computed f'(x) (read-only, with an "Edit" toggle to override).
- Fields: x0, x(-1) (Secant only, hidden for Newton), tolerance (default 0.0001 %), max iterations (default 50).
- Method selector: Newton-Raphson / Secant / Both (compare).
- Buttons: Solve, Clear, Load Example.

### 6.2 Iteration Table

Columns for Newton-Raphson:

| i | x(i) | f(x(i)) | f'(x(i)) | x(i+1) | Error (%) |
|---|---|---|---|---|---|

Columns for Secant:

| i | x(i-1) | x(i) | f(x(i-1)) | f(x(i)) | x(i+1) | Error (%) |
|---|---|---|---|---|---|---|

- Uses `ttk.Treeview` with a scrollbar.
- Number of decimal places is adjustable (default 6).
- The final row is highlighted.

### 6.3 Result Summary

Shows: the root, f(root), number of iterations, final error, and status (converged / failed and why).

### 6.4 Function Plot

- Graph of f(x) around the root with the x-axis drawn.
- The root marked with a dot.
- Newton-Raphson: tangent lines drawn for each iteration.
- Secant: secant lines drawn for each iteration.
- matplotlib toolbar for zoom and pan.

### 6.5 Method Comparison

When "Both" is selected:

- Two tables side by side (or in two tabs).
- A summary row: iterations, root, final error, time taken for each method.
- A convergence chart: error (log scale) vs iteration, one line per method. This shows Newton's quadratic convergence vs Secant's superlinear convergence.

### 6.6 Export

- Export iteration table to CSV.
- Save the plot as PNG.

## 7. Bonus Features

Ordered by value for the grade versus effort.

1. **Step-by-step mode**: "Next Step" button that runs one iteration at a time and updates the table and the plot, so the instructor can watch the method work.
2. **Animated tangent / secant lines**: play the iterations as an animation (matplotlib `FuncAnimation`).
3. **Convergence order estimate**: compute the order of convergence from the last iterations, `p ≈ ln(e(i+1)/e(i)) / ln(e(i)/e(i-1))`, and show it (expected about 2 for Newton, about 1.618 for Secant).
4. **Modified Secant method**: a third option that uses a small perturbation δ instead of two guesses: `x(i+1) = x(i) - δ·x(i)·f(x(i)) / (f(x(i)+δ·x(i)) - f(x(i)))`.
5. **Bisection baseline**: run Bisection on the same function to show why open methods are faster (and when they fail).
6. **Example library**: dropdown of classic textbook problems, including cases where a method fails, e.g.
   - `x**3 - 2*x - 5` (normal case)
   - `exp(-x) - x`
   - `cos(x) - x`
   - `x**3 - 2*x + 2` with x0 = 0 (Newton cycles between 0 and 1)
   - `atan(x)` with x0 = 1.5 (Newton diverges)
7. **Auto-guess helper**: scan an interval for sign changes and suggest good starting values.
8. **Light / dark theme toggle**.
9. **Keyboard shortcuts**: Enter = Solve, Ctrl+S = Export CSV, Ctrl+L = Clear.
10. **Export full report**: one PDF with inputs, table, plot and summary (matplotlib `PdfPages`).
11. **Standalone executable** built with PyInstaller.
12. **Unit tests** that check results against known roots and against `scipy.optimize.newton` if available.

## 8. Non-Functional Requirements

- Runs with one install command and one run command.
- Solves a normal problem in under 1 second.
- GUI must not freeze; long runs are limited by max iterations.
- Never uses `eval()` on user input; parsing goes through SymPy only.
- Window resizes cleanly (minimum 1000 × 650).
- Code is commented and readable for grading.

## 9. Project Structure

```
open-methods-root-finder/
├── main.py               # Entry point, starts the app
├── requirements.txt      # sympy, numpy, matplotlib
├── README.md             # How to install and run, screenshots
├── core/
│   ├── parser.py         # Text -> SymPy expression, f(x), f'(x)
│   ├── newton.py         # Newton-Raphson implementation
│   ├── secant.py         # Secant (and modified secant) implementation
│   └── result.py         # Iteration and Result data classes
├── gui/
│   ├── app.py            # Main window and layout
│   ├── input_panel.py    # Function and parameter inputs
│   ├── table_panel.py    # Iteration tables
│   ├── plot_panel.py     # matplotlib canvas
│   └── compare_panel.py  # Side-by-side comparison and convergence chart
├── utils/
│   └── export.py         # CSV, PNG, PDF export
└── tests/
    ├── test_newton.py
    └── test_secant.py
```

Rule: the `core/` folder has no Tkinter code, so the math can be tested on its own.

## 10. Core Data Model

```python
@dataclass
class Iteration:
    i: int
    x_prev: float | None   # Secant only
    x: float
    fx: float
    dfx: float | None      # Newton only
    x_next: float
    error: float | None    # % relative error

@dataclass
class Result:
    method: str
    root: float | None
    iterations: list[Iteration]
    converged: bool
    message: str
    elapsed_ms: float
```

## 11. GUI Layout

```
+---------------------------------------------------------------+
| Open Methods Root Finder                        [Theme] [?]  |
+----------------------+----------------------------------------+
| f(x):  [__________]  |                                        |
| f'(x): x**2 - 2 [Edit]|           Function plot              |
| Method: (o) Newton   |        (tangent / secant lines)        |
|         ( ) Secant   |                                        |
|         ( ) Both     |                                        |
| x0:   [____]         +----------------------------------------+
| x-1:  [____]         |  Iteration table  |  Comparison tab    |
| Tol %:[____]         |                                        |
| Max it:[___]         |                                        |
| [Solve] [Step] [Clear]|                                       |
| Examples: [v]        +----------------------------------------+
| Result: root = ...   |  [Export CSV] [Save Plot] [Report PDF] |
+----------------------+----------------------------------------+
```

## 12. Test Cases

| Function | Method | Start | Expected root |
|---|---|---|---|
| `x**3 - 2*x - 5` | Newton | x0 = 2 | 2.0945515 |
| `x**3 - 2*x - 5` | Secant | x-1 = 2, x0 = 3 | 2.0945515 |
| `exp(-x) - x` | Newton | x0 = 0 | 0.5671433 |
| `exp(-x) - x` | Secant | x-1 = 0, x0 = 1 | 0.5671433 |
| `cos(x) - x` | Newton | x0 = 1 | 0.7390851 |
| `x**2 - 4` | Newton | x0 = 0 | Error: derivative is zero |
| `x**3 - 2*x + 2` | Newton | x0 = 0 | Does not converge (cycles) |
| `atan(x)` | Newton | x0 = 1.5 | Diverges |
| `abc + ` | any | any | Error: could not read the function |

## 13. Milestones

| # | Milestone | Done when |
|---|---|---|
| 1 | Core math | `newton.py`, `secant.py`, `parser.py` pass all tests in section 12 |
| 2 | Basic GUI | Inputs, Solve button, table and result summary work |
| 3 | Plot | Function, root and tangent/secant lines drawn |
| 4 | Comparison | "Both" mode with convergence chart |
| 5 | Export | CSV and PNG export work |
| 6 | Bonus | Step mode, examples, convergence order, theme, PDF report |
| 7 | Polish | README with screenshots, error messages checked, PyInstaller build |

## 14. Acceptance Criteria

- Both methods give roots matching section 12 to at least 6 decimal places.
- Every failure case in section 5.4 shows a message and the app keeps running.
- Table, plot and comparison update after each Solve.
- A new user can install and run the app in under 2 minutes using the README.

## 15. requirements.txt

```
sympy>=1.12
numpy>=1.26
matplotlib>=3.8
pytest>=8.0
```
