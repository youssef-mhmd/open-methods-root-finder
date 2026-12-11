"""The JSON API for the course topics beside root finding: interpolation, integration,
iterative linear systems, LU decomposition and curve fitting.

Every endpoint takes the form's text as typed, reads it with the helpers here, calls the method
in core/, and returns the numbers plus ready-made table rows (formatted with the chosen decimals).
"""

from __future__ import annotations

import math
import re

import sympy as sp
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..core import curve_fitting as cf
from ..core.integration import simpson, trapezoidal
from ..core.interpolation import lagrange_interpolate, newton_interpolate, newton_value
from ..core.linear_systems import DEFAULT_MAX_ITER as LS_MAX_ITER
from ..core.linear_systems import DEFAULT_TOL as LS_TOL
from ..core.linear_systems import gauss_seidel, jacobi
from ..core.lu import lu_solve
from ..core.parser import ParseError, UndefinedError, parse_function
from ..utils.formatting import fmt

router = APIRouter(prefix="/api")

CURVE_POINTS = 241


def bad(message: str) -> HTTPException:
    return HTTPException(status_code=400, detail=message)


# ----- reading the form ---------------------------------------------------------------

def numbers(text: str, name: str) -> list[float]:
    """'1, 4, 6' or '1 4 6' or '1; 4; 6' -> [1.0, 4.0, 6.0]."""
    parts = [p for p in re.split(r"[,;\s]+", text.strip()) if p]
    if not parts:
        raise bad(f"Enter the {name}.")
    values = []
    for p in parts:
        try:
            v = float(p)
        except ValueError:
            raise bad(f"{name[0].upper() + name[1:]}: '{p}' is not a number.") from None
        if not math.isfinite(v):
            raise bad(f"{name[0].upper() + name[1:]}: '{p}' is not a finite number.")
        values.append(v)
    return values


def number(text: str, name: str) -> float:
    values = numbers(text, name)
    if len(values) != 1:
        raise bad(f"{name[0].upper() + name[1:]} must be one number.")
    return values[0]


def whole(text: str, name: str, lo: int, hi: int) -> int:
    try:
        v = int(str(text).strip())
    except ValueError:
        raise bad(f"{name[0].upper() + name[1:]} must be a whole number.") from None
    if not lo <= v <= hi:
        raise bad(f"{name[0].upper() + name[1:]} must be between {lo} and {hi}.")
    return v


def matrix(text: str) -> list[list[float]]:
    """One row of A per line (or rows separated by ';' on one line)."""
    lines = [line for line in re.split(r"[\n;]+", text.strip()) if line.strip()]
    if not lines:
        raise bad("Enter the matrix A, one row per line.")
    rows = [numbers(line.replace(";", " "), f"row {i + 1} of A") for i, line in enumerate(lines)]
    if len(rows) > 10:
        raise bad("A can have at most 10 rows here.")
    return rows


def fmt_all(values: list[float], decimals: int) -> list[str]:
    return [fmt(v, decimals) for v in values]


def _span(lo: float, hi: float, pad: float = 0.1) -> tuple[float, float]:
    width = hi - lo if hi > lo else 1.0
    return lo - pad * width, hi + pad * width


def _curve(f, lo: float, hi: float) -> dict:
    xs, ys = [], []
    for k in range(CURVE_POINTS):
        x = lo + (hi - lo) * k / (CURVE_POINTS - 1)
        try:
            y = f(x)
        except (ArithmeticError, ValueError, TypeError):
            y = None
        xs.append(x)
        ys.append(y if y is not None and math.isfinite(y) else None)
    return {"x": xs, "y": ys}


# ----- 1. Interpolation ---------------------------------------------------------------

class InterpolationBody(BaseModel):
    xs: str = ""
    ys: str = ""
    x: str = ""
    method: str = "newton"  # newton, lagrange or both
    decimals: int = Field(default=6, ge=0, le=15)


def _newton_form(xs: list[float], coefficients: list[float]) -> str:
    """P(x) = b0 + b1 (x - x0) + b2 (x - x0)(x - x1) + ..."""
    parts = []
    for k, b in enumerate(coefficients):
        factors = "".join(f"(x {'-' if xi >= 0 else '+'} {abs(xi):g})" for xi in xs[:k])
        parts.append(f"{b:.6g}" + (f" {factors}" if factors else ""))
    return "P(x) = " + " + ".join(parts).replace("+ -", "- ")


def _expanded(xs: list[float], coefficients: list[float]) -> str:
    """The same polynomial multiplied out: a0 + a1 x + a2 x^2 + ..."""
    x = sp.Symbol("x")
    poly = sp.Integer(0)
    product = sp.Integer(1)
    for k, b in enumerate(coefficients):
        poly += sp.Float(b) * product
        product *= x - sp.Float(xs[k])
    coeffs = sp.Poly(sp.expand(poly), x).all_coeffs()[::-1]
    parts = []
    for k, c in enumerate(coeffs):
        c = float(c)
        if abs(c) < 1e-12:
            continue
        term = f"{abs(c):.6g}" + ("" if k == 0 else " x" if k == 1 else f" x^{k}")
        parts.append(("- " if c < 0 else "+ ") + term)
    text = " ".join(parts) or "0"
    return "P(x) = " + (text[2:] if text.startswith("+ ") else "-" + text[2:])


@router.post("/interpolate")
def interpolate(body: InterpolationBody) -> dict:
    xs = numbers(body.xs, "x values")
    ys = numbers(body.ys, "y values")
    at = number(body.x, "the x to estimate")
    if body.method not in ("newton", "lagrange", "both"):
        raise bad("Unknown method.")
    if len(xs) > 15:
        raise bad("Use at most 15 points here.")
    d = body.decimals
    try:
        newton = newton_interpolate(xs, ys, at)
        lagrange = lagrange_interpolate(xs, ys, at)
    except ValueError as exc:
        raise bad(str(exc)) from None
    n = len(xs)
    order = sorted(range(n), key=lambda i: xs[i])
    lo, hi = _span(min(xs + [at]), max(xs + [at]))
    out: dict = {
        "value": newton.value,
        "value_text": fmt(newton.value, d),
        "degree": n - 1,
        "expanded": _expanded(xs, newton.coefficients),
        "points": {"x": [xs[i] for i in order], "y": [ys[i] for i in order]},
        "at": {"x": at, "y": newton.value},
        "curve": _curve(lambda x: newton_value(xs, newton.coefficients, x)[0], lo, hi),
        "results": [],
    }
    if body.method in ("newton", "both"):
        columns = ["i", "x(i)", "f[x(i)]"] + [f"{'1st' if j == 1 else '2nd' if j == 2 else '3rd' if j == 3 else f'{j}th'} divided difference"
                                                for j in range(1, n)]
        rows = [[str(i), fmt(xs[i], d)] + [fmt(v, d) for v in newton.table[i]] + [""] * (i) for i in range(n)]
        terms = [[str(k), fmt(b, d), fmt(t, d)] for k, (b, t) in enumerate(zip(newton.coefficients, newton.terms))]
        out["results"].append({
            "method": "Newton's divided difference",
            "value": fmt(newton.value, d),
            "polynomial": _newton_form(xs, newton.coefficients),
            "table": {"columns": columns, "rows": rows},
            "terms": {"columns": ["k", "b(k)", "b(k) · (x − x0)…(x − x(k−1))"], "rows": terms},
        })
    if body.method in ("lagrange", "both"):
        rows = [[str(i), fmt(xs[i], d), fmt(ys[i], d), fmt(lagrange.basis[i], d), fmt(lagrange.terms[i], d)]
                for i in range(n)]
        rows.append(["Σ", "", "", fmt(sum(lagrange.basis), d), fmt(lagrange.value, d)])
        out["results"].append({
            "method": "Lagrange",
            "value": fmt(lagrange.value, d),
            "polynomial": "P(x) = " + " + ".join(f"y{i} L{i}(x)" for i in range(n)),
            "table": {"columns": ["i", "x(i)", "y(i)", f"L(i)({at:g})", f"y(i) · L(i)({at:g})"], "rows": rows},
            "terms": None,
        })
    return out


# ----- 4. Numerical integration -------------------------------------------------------

class IntegrationBody(BaseModel):
    function: str = ""
    a: str = ""
    b: str = ""
    n: str = "4"
    method: str = "trapezoidal"  # trapezoidal, simpson or both
    decimals: int = Field(default=6, ge=0, le=15)


def _exact_integral(func, a: float, b: float) -> float | None:
    """A reference value to measure the error against (SymPy's high-precision quadrature)."""
    try:
        x = next(iter(func.expr.free_symbols), sp.Symbol("x"))  # the parser's own x
        value = sp.Integral(func.expr, (x, a, b)).evalf(15)
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError, ArithmeticError):
        return None


@router.post("/integrate")
def integrate(body: IntegrationBody) -> dict:
    try:
        func = parse_function(body.function)
    except ParseError as exc:
        raise bad(str(exc)) from None
    a = number(body.a, "a")
    b = number(body.b, "b")
    n = whole(body.n, "n", 1, 1000)
    if body.method not in ("trapezoidal", "simpson", "both"):
        raise bad("Unknown method.")
    d = body.decimals

    def f(x: float) -> float:
        try:
            return func.f(x)
        except (UndefinedError, OverflowError):
            return math.nan

    rules = {"trapezoidal": [trapezoidal], "simpson": [simpson], "both": [trapezoidal, simpson]}[body.method]
    results = []
    try:
        for rule in rules:
            results.append(rule(f, a, b, n))
    except ValueError as exc:
        raise bad(str(exc)) from None
    exact = _exact_integral(func, a, b)
    out = []
    for r in results:
        rows = [[str(i), fmt(x, d), fmt(y, d), str(w), fmt(w * y, d)] for i, (x, y, w) in enumerate(zip(r.xs, r.fxs, r.weights))]
        rows.append(["Σ", "", "", "", fmt(r.total, d)])
        factor = "h/2" if r.method == "Trapezoidal" else "h/3"
        error = abs((exact - r.value) / exact) * 100 if exact not in (None, 0) else None
        out.append({
            "method": r.method,
            "value": r.value,
            "value_text": fmt(r.value, d),
            "h": fmt(r.h, d),
            "formula": f"I ≈ {factor} × Σ = ({fmt(r.h, d)} / {factor[-1]}) × {fmt(r.total, d)} = {fmt(r.value, d)}",
            "error": None if error is None else fmt(error, d) + " %",
            "table": {"columns": ["i", "x(i)", "f(x(i))", "weight", "weight · f(x(i))"], "rows": rows},
            "xs": r.xs,
            "fxs": r.fxs,
        })
    lo, hi = sorted((a, b))
    plo, phi = _span(lo, hi)
    return {
        "results": out,
        "exact": None if exact is None else fmt(exact, d),
        "curve": _curve(f, plo, phi),
        "a": a,
        "b": b,
        "label": func.inline(),
    }


# ----- 5. Iterative linear systems ----------------------------------------------------

class LinearSystemBody(BaseModel):
    a: str = ""
    b: str = ""
    x0: str = ""
    tol: str = f"{LS_TOL:g}"
    max_iter: str = str(LS_MAX_ITER)
    method: str = "jacobi"  # jacobi, gauss_seidel or both
    decimals: int = Field(default=6, ge=0, le=15)


def _system(body) -> tuple[list[list[float]], list[float]]:
    a = matrix(body.a)
    b = numbers(body.b, "b")
    return a, b


@router.post("/linear-system")
def linear_system(body: LinearSystemBody) -> dict:
    a, b = _system(body)
    x0 = numbers(body.x0, "starting guess") if body.x0.strip() else None
    tol = number(body.tol, "tolerance")
    if tol < 0:
        raise bad("Tolerance must be zero or positive.")
    max_iter = whole(body.max_iter, "max iterations", 1, 10_000)
    if body.method not in ("jacobi", "gauss_seidel", "both"):
        raise bad("Unknown method.")
    d = body.decimals
    methods = {"jacobi": [jacobi], "gauss_seidel": [gauss_seidel], "both": [jacobi, gauss_seidel]}[body.method]
    try:
        results = [m(a, b, x0, tol, max_iter) for m in methods]
    except ValueError as exc:
        raise bad(str(exc)) from None
    n = len(a)
    start = x0 if x0 is not None else [0.0] * n
    out = []
    for r in results:
        columns = ["k"] + [f"x{i + 1}" for i in range(n)] + [f"ε{i + 1} (%)" for i in range(n)] + ["max ε (%)"]
        rows = [["0"] + fmt_all(start, d) + ["—"] * n + ["—"]]
        for s in r.steps:
            rows.append([str(s.k)] + fmt_all(s.x, d) + [fmt(e, d) for e in s.errors] + [fmt(s.max_error, d)])
        errors = [(s.k, s.max_error) for s in r.steps if s.max_error]
        out.append({
            "method": r.method,
            "converged": r.converged,
            "message": r.message,
            "x": None if r.x is None else fmt_all(r.x, d),
            "iterations": len(r.steps),
            "table": {"columns": columns, "rows": rows},
            "errors": {"iteration": [k for k, _ in errors], "error": [e for _, e in errors]},
        })
    return {"results": out, "dominant": results[0].diagonally_dominant, "size": n}


# ----- 6. LU decomposition ------------------------------------------------------------

class LUBody(BaseModel):
    a: str = ""
    b: str = ""
    decimals: int = Field(default=6, ge=0, le=15)


@router.post("/lu")
def lu(body: LUBody) -> dict:
    a, b = _system(body)
    d = body.decimals
    try:
        r = lu_solve(a, b)
    except ValueError as exc:
        raise bad(str(exc)) from None
    n = len(a)
    steps = []
    for s in r.steps:
        m = fmt(s.multiplier, d)
        steps.append({
            "text": f"m{s.row + 1}{s.pivot_row + 1} = {m}:  R{s.row + 1} ← R{s.row + 1} − ({m}) × R{s.pivot_row + 1}",
            "matrix": [fmt_all(row, d) for row in s.after],
            "row": s.row,
        })
    residual = [sum(a[i][j] * r.x[j] for j in range(n)) - b[i] for i in range(n)]
    return {
        "a": [fmt_all(row, d) for row in a],
        "b": fmt_all(b, d),
        "lower": [fmt_all(row, d) for row in r.lower],
        "upper": [fmt_all(row, d) for row in r.upper],
        "steps": steps,
        "y": fmt_all(r.y, d),
        "x": fmt_all(r.x, d),
        "check": max(abs(v) for v in residual),
    }


# ----- 7. Curve fitting ---------------------------------------------------------------

class FitBody(BaseModel):
    xs: str = ""
    ys: str = ""
    model: str = "linear"  # linear, polynomial, exponential or power
    degree: str = "2"
    decimals: int = Field(default=6, ge=0, le=15)


@router.post("/fit")
def fit(body: FitBody) -> dict:
    xs = numbers(body.xs, "x values")
    ys = numbers(body.ys, "y values")
    if len(xs) > 200:
        raise bad("Use at most 200 points here.")
    d = body.decimals
    try:
        if body.model == "linear":
            r = cf.linear_fit(xs, ys)
        elif body.model == "polynomial":
            r = cf.polynomial_fit(xs, ys, whole(body.degree, "degree", 1, 8))
        elif body.model == "exponential":
            r = cf.exponential_fit(xs, ys)
        elif body.model == "power":
            r = cf.power_fit(xs, ys)
        else:
            raise bad("Unknown model.")
    except ValueError as exc:
        raise bad(str(exc)) from None

    # the working table: the values the straight line was fitted to, then the fit itself
    big_x_name = {"power": "X = log x"}.get(r.model, "x")
    big_y_name = {"exponential": "Y = ln y", "power": "Y = log y"}.get(r.model, "y")
    rows = []
    if r.line is not None:
        columns = ["i", "x", "y"]
        if r.model == "power":
            columns.append(big_x_name)
        if r.model in ("exponential", "power"):
            columns.append(big_y_name)
        columns += ["X²" if r.model == "power" else "x²", ("X·Y" if r.model == "power" else "x·Y") if r.model != "linear" else "x·y",
                    "ŷ", "y − ŷ"]
        for i, (x, y, bx, by, p) in enumerate(zip(r.xs, r.ys, r.big_x, r.big_y, r.predicted)):
            row = [str(i + 1), fmt(x, d), fmt(y, d)]
            if r.model == "power":
                row.append(fmt(bx, d))
            if r.model in ("exponential", "power"):
                row.append(fmt(by, d))
            row += [fmt(bx * bx, d), fmt(bx * by, d), fmt(p, d), fmt(y - p, d)]
            rows.append(row)
        sums = ["Σ", fmt(sum(r.xs), d), fmt(sum(r.ys), d)]
        if r.model == "power":
            sums.append(fmt(r.line.sum_x, d))
        if r.model in ("exponential", "power"):
            sums.append(fmt(r.line.sum_y, d))
        sums += [fmt(r.line.sum_x2, d), fmt(r.line.sum_xy, d), "", ""]
        rows.append(sums)
        ln = r.line
        steps = [
            f"n = {ln.n}",
            f"a1 = (n ΣXY − ΣX ΣY) / (n ΣX² − (ΣX)²) = ({ln.n} × {fmt(ln.sum_xy, d)} − {fmt(ln.sum_x, d)} × {fmt(ln.sum_y, d)})"
            f" / ({ln.n} × {fmt(ln.sum_x2, d)} − {fmt(ln.sum_x, d)}²) = {fmt(ln.a1, d)}",
            f"a0 = ΣY/n − a1 ΣX/n = {fmt(ln.sum_y / ln.n, d)} − {fmt(ln.a1, d)} × {fmt(ln.sum_x / ln.n, d)} = {fmt(ln.a0, d)}",
        ]
        if r.model == "exponential":
            steps.append(f"a = e^a0 = {fmt(r.coefficients['a'], d)},  b = a1 = {fmt(r.coefficients['b'], d)}")
        if r.model == "power":
            steps.append(f"a = 10^a0 = {fmt(r.coefficients['a'], d)},  b = a1 = {fmt(r.coefficients['b'], d)}")
        normal = None
    else:
        columns = ["i", "x", "y", "ŷ", "y − ŷ"]
        rows = [[str(i + 1), fmt(x, d), fmt(y, d), fmt(p, d), fmt(y - p, d)]
                for i, (x, y, p) in enumerate(zip(r.xs, r.ys, r.predicted))]
        m = len(r.coefficients) - 1
        normal = {
            "columns": [f"a{k}" for k in range(m + 1)] + ["= Σ xʲ y"],
            "rows": [fmt_all(row, d) for row in r.normal_matrix],
        }
        steps = ["Normal equations: Σ x^(j+k) a(k) = Σ x^j y for j = 0 … " + str(m) + ", solved with LU decomposition."]

    lo, hi = _span(min(xs), max(xs))
    if r.model == "power":
        lo = max(lo, min(xs) / 2)
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    return {
        "model": r.model,
        "equation": r.equation,
        "coefficients": [[k, fmt(v, d)] for k, v in r.coefficients.items()],
        "r2": fmt(r.r2, d),
        "r": fmt(math.sqrt(max(r.r2, 0.0)), d),
        "std_error": None if r.std_error is None else fmt(r.std_error, d),
        "st": fmt(r.st, d),
        "sr": fmt(r.sr, d),
        "steps": steps,
        "table": {"columns": columns, "rows": rows},
        "normal": normal,
        "points": {"x": [xs[i] for i in order], "y": [ys[i] for i in order]},
        "curve": _curve(lambda x: cf.model_value(r, x), lo, hi),
    }
