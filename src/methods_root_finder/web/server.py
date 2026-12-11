"""FastAPI server: a small JSON API around core/, plus the built web page.

The page is a React app. Its source is in frontend/ at the top of the repository, and its built
files are in web/static (committed, so running the app needs no Node).
"""

from __future__ import annotations

import io
import sys
import tempfile
import threading
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ..core._common import DEFAULT_MAX_ITER, DEFAULT_TOL
from ..core.analysis import discuss, truncate
from ..core.examples import EXAMPLES
from ..core.modified_secant import DEFAULT_DELTA
from ..core.parser import ParseError, parse_function
from ..core.result import Result
from ..core.suggest import suggest_settings
from ..utils.compare import COMPARE_COLUMNS, comparison_rows, error_series
from ..utils.export import write_csv, write_report
from ..utils.formatting import table_rows
from ..utils.plotting import MAX_STEP_LINES, function_figure, convergence_figure, plot_window, sample, step_lines, y_limits
from . import inputs as forms
from .topics import router as topics_router
from .inputs import DEFAULT_SCAN, METHODS, Form, InputError, SolveInputs

TITLE = "Numerical Methods"
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title=TITLE)
app.include_router(topics_router)


# ----- request bodies -----------------------------------------------------------------

class FormBody(BaseModel):
    function: str = ""
    derivative: str | None = None
    method: str = "newton"
    x0: str = ""
    x_prev: str = ""
    delta: str = f"{DEFAULT_DELTA:g}"
    tol: str = f"{DEFAULT_TOL:g}"
    max_iter: str = str(DEFAULT_MAX_ITER)
    scan_from: str = f"{DEFAULT_SCAN[0]:g}"
    scan_to: str = f"{DEFAULT_SCAN[1]:g}"

    def form(self) -> Form:
        return Form(**self.model_dump(include=set(FormBody.model_fields)))


class SolveBody(FormBody):
    steps: int | None = Field(default=None, ge=1)  # step mode: show only this many iterations
    decimals: int = Field(default=6, ge=0, le=15)


class ExportBody(SolveBody):
    dark: bool = False  # Save Plot: draw the PNG in the page's dark colours


class ParseBody(BaseModel):
    function: str = ""
    derivative: str | None = None


class SuggestBody(BaseModel):
    function: str = ""
    scan_from: str = f"{DEFAULT_SCAN[0]:g}"
    scan_to: str = f"{DEFAULT_SCAN[1]:g}"
    index: int = 0


class SampleBody(ParseBody):
    lo: float
    hi: float


# ----- helpers -------------------------------------------------------------------------

def _read(body: FormBody) -> SolveInputs:
    try:
        return forms.read(body.form())
    except (ParseError, InputError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


def _run(body: SolveBody) -> tuple[SolveInputs, list[Result], list[bool], int]:
    """Run the methods. In step mode, cut each result to ``steps`` iterations (PRD bonus 1)."""
    inputs = _read(body)
    full = forms.run_methods(inputs)
    total = max((len(r.iterations) for r in full), default=0)
    if body.steps is None:
        return inputs, full, [False] * len(full), total
    shown = [truncate(r, body.steps) for r in full]
    return inputs, shown, [s is not r for s, r in zip(shown, full)], total


def _num(value: float | None) -> float | None:
    """JSON has no inf or NaN: send None for them."""
    if value is None or value != value or value in (float("inf"), float("-inf")):
        return None
    return value


def _plot(inputs: SolveInputs, results: list[Result]) -> dict:
    lo, hi = plot_window(results, inputs.starts())
    xs, ys = sample(inputs.func, lo, hi)
    import numpy as np

    finite = np.array([y for y in ys if y is not None], dtype=float)
    iterate_ys = [it.fx for r in results for it in r.iterations[:MAX_STEP_LINES] if lo <= it.x <= hi]
    limits = y_limits(finite, iterate_ys) if finite.size else None
    methods = []
    for r in results:
        lines = []
        for points in step_lines(r, x_range=(lo, hi)):
            x_next = points[-1][0]
            try:
                y_next = _num(inputs.func.f(x_next))
            except (ArithmeticError, ValueError):
                y_next = None
            lines.append({"points": [[_num(x), _num(y)] for x, y in points], "drop": y_next})
        methods.append({"method": r.method, "lines": lines, "root": _num(r.root)})
    return {
        "x": [lo, hi],
        "y": list(limits) if limits else None,
        "curve": {"x": xs, "y": ys},
        "methods": methods,
        "label": inputs.func.text,
    }


def _result_json(r: Result, inputs: SolveInputs, decimals: int, stepping: bool) -> dict:
    columns, rows = table_rows(r, decimals)
    iters, errors = error_series(r)
    return {
        "method": r.method,
        "converged": r.converged,
        "root": _num(r.root),
        "columns": list(columns),
        "rows": [list(row) for row in rows],
        "next": [_num(it.x_next) for it in r.iterations],  # x(i+1) at full precision, for the correct digits
        "errors": {"iteration": iters, "error": errors},
        "summary": forms.summary(r, inputs.func, decimals, stepping),
    }


# ----- API -----------------------------------------------------------------------------

@app.get("/api/meta")
def meta() -> dict:
    """Everything the page needs to draw the form."""
    return {
        "title": TITLE,
        "methods": METHODS,
        "examples": [asdict(ex) for ex in EXAMPLES],
        "defaults": asdict(Form()),
    }


@app.post("/api/parse")
def parse(body: ParseBody) -> dict:
    """Live preview: f(x) on one line and the automatic f'(x), or what looks wrong."""
    try:
        func = parse_function(body.function)
    except ParseError as exc:
        return {"ok": False, "hint": exc.hint, "inline": None, "derivative": None}
    derivative_ok = True
    if body.derivative is not None:
        try:
            parse_function(body.function, derivative=body.derivative)
        except ParseError:
            derivative_ok = False
    return {"ok": True, "hint": "", "inline": func.inline(), "derivative": func.derivative_text,
            "derivative_ok": derivative_ok}


@app.post("/api/suggest")
def suggest(body: SuggestBody) -> dict:
    """Starting values (and max iterations) on which every method reaches root number ``index``."""
    try:
        func = parse_function(body.function)
        lo = forms.number(body.scan_from, "Scan start")
        hi = forms.number(body.scan_to, "Scan end")
    except (ParseError, InputError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    tip = suggest_settings(func, lo, hi, index=body.index)
    return {
        "x0": None if tip.x0 is None else f"{tip.x0:.6g}",
        "x_prev": None if tip.x_prev is None else f"{tip.x_prev:.6g}",
        "max_iter": str(tip.max_iter),
        "bisection_ok": tip.bisection_ok,
        "message": tip.message,
        "roots": len(tip.roots),
    }


@app.post("/api/solve")
def solve(body: SolveBody) -> dict:
    inputs, results, in_progress, total = _run(body)
    stepping = any(in_progress)
    return {
        "results": [_result_json(r, inputs, body.decimals, s) for r, s in zip(results, in_progress)],
        "comparison": {"columns": list(COMPARE_COLUMNS), "rows": [list(r) for r in comparison_rows(results, body.decimals)]},
        "discussion": [{"heading": h, "body": b} for h, b in discuss(results)] if len(results) >= 2 else [],
        "plot": _plot(inputs, results),
        "steps": {"shown": body.steps, "total": total, "stepping": stepping},
        "derivative": inputs.func.derivative_text,
    }


@app.post("/api/sample")
def sample_curve(body: SampleBody) -> dict:
    """f(x) over a new x-range, after zooming or panning the plot."""
    try:
        func = parse_function(body.function, derivative=body.derivative)
    except ParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    if not (body.hi > body.lo):
        raise HTTPException(status_code=400, detail="The range is empty.")
    xs, ys = sample(func, body.lo, body.hi)
    return {"x": xs, "y": ys}


def _download(data: bytes, filename: str, media_type: str) -> Response:
    return Response(data, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


def _write_to_bytes(write, suffix: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"out{suffix}"
        write(path)
        return path.read_bytes()


@app.post("/api/export/csv")
def export_csv(body: ExportBody) -> Response:
    """Every iteration of every method, full precision, in one CSV."""
    _, results, _, _ = _run(body)
    data = _write_to_bytes(lambda p: write_csv(results, p), ".csv")
    return _download(data, "iterations.csv", "text/csv")


@app.post("/api/export/png")
def export_png(body: ExportBody) -> Response:
    """The function plot as a PNG, in the page's light or dark colours."""
    inputs, results, _, _ = _run(body)
    buffer = io.BytesIO()
    function_figure(inputs.func, results, inputs.starts(), dark=body.dark).savefig(buffer, format="png", dpi=150,
                                                                                   bbox_inches="tight")
    return _download(buffer.getvalue(), "plot.png", "image/png")


@app.post("/api/export/pdf")
def export_pdf(body: ExportBody) -> Response:
    """Inputs, summary, discussion, both charts and every iteration table in one PDF."""
    inputs, results, _, _ = _run(body)
    figures = [function_figure(inputs.func, results, inputs.starts()), convergence_figure(results)]
    data = _write_to_bytes(lambda p: write_report(p, inputs.describe(), results, figures, body.decimals), ".pdf")
    return _download(data, "report.pdf", "application/pdf")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


if (STATIC_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")


HOST = "127.0.0.1"
# Each of my web apps has its own port, so they can run at the same time:
# call-center-queue 8001, open-methods-root-finder 8002, census-income-ml 8003.
PORT = 8002


def port_in_use(host: str, port: int) -> bool:
    """True if another program is already using this address."""
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        if s.connect_ex((host, port)) == 0:  # something answered: a server is running there
            return True
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
        except OSError:
            return True
    return False


def run(open_browser: bool = True) -> None:
    """Start the server and open the page in the default browser."""
    import webbrowser

    import uvicorn

    url = f"http://{HOST}:{PORT}"
    if port_in_use(HOST, PORT):
        # Stop here instead of opening the browser on whatever is already using the port.
        print(
            f"Port {PORT} is already in use, so {TITLE} can't start.\n"
            f"Another program (maybe this app in another terminal) is running at {url}.\n"
            f"Stop it with Ctrl+C in its terminal, then run  uv run main.py  again."
        )
        sys.exit(1)
    print(f"{TITLE} running at {url}  (Ctrl+C to stop)")
    if open_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host=HOST, port=PORT)
