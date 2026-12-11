"""FastAPI server: a small JSON API around core/, plus the built web page.

The page is a React app. Its source is in frontend/ at the top of the repository, and its built
files are in web/static (committed, so running the app needs no Node).
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ..animation.render import APP_METHODS, QUALITY_LABELS, make_videos, manim_available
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
from .inputs import DEFAULT_SCAN, METHODS, Form, InputError, SolveInputs

TITLE = "Open Methods Root Finder"
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title=TITLE)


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


class VideoBody(FormBody):
    quality: str = "low"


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
        "qualities": QUALITY_LABELS,
        "video": manim_available(),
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


# ----- Manim videos --------------------------------------------------------------------

def default_video_dir() -> Path:
    """A new folder per render under the user's Videos folder."""
    base = Path.home() / "Videos"
    if not base.is_dir():
        base = Path.home()
    return base / TITLE / datetime.now().strftime("%Y-%m-%d %H%M%S")


def open_path(path: str | Path) -> None:
    """Open a video or folder with the system's default program."""
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606 - the user's own file
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])
    except OSError:
        pass  # nothing to open it with: the page still shows where it is


VIDEO_JOBS: dict[str, dict] = {}
_video_lock = threading.Lock()


@app.post("/api/video")
def start_video(body: VideoBody) -> dict:
    """Render Manim videos of the current inputs in the background; poll /api/video/{job}."""
    inputs = _read(body)
    if not manim_available():
        raise HTTPException(status_code=400, detail="Video needs Manim. Install it with: uv sync")
    if body.quality not in QUALITY_LABELS:
        raise HTTPException(status_code=400, detail="Unknown video quality.")
    with _video_lock:
        if any(job["status"] == "rendering" for job in VIDEO_JOBS.values()):
            raise HTTPException(status_code=409, detail="A video is already rendering.")
        job_id = uuid.uuid4().hex[:12]
        videos = APP_METHODS[inputs.method]
        folder = default_video_dir()
        job = {"id": job_id, "status": "rendering", "total": len(videos), "done": 0, "videos": {}, "failed": [],
               "folder": str(folder), "folder_name": folder.name, "started": time.perf_counter(), "seconds": None,
               "error": None}
        VIDEO_JOBS[job_id] = job
    problem = forms.video_problem(body.form(), inputs)

    def on_result(video: str, path: str | None, error: str | None) -> None:
        with _video_lock:
            job["done"] += 1
            if error:
                job["failed"].append(f"{video}: {error}")
            elif path:
                job["videos"][video] = path

    def work() -> None:
        try:
            make_videos(videos, problem, folder, body.quality, on_result=on_result)
        except Exception as exc:  # e.g. the process pool could not start
            job["error"] = f"{type(exc).__name__}: {exc}"
        with _video_lock:
            job["seconds"] = round(time.perf_counter() - job["started"])
            job["status"] = "done" if job["videos"] and not job["error"] else "failed"
            if job["status"] == "failed" and not job["error"]:
                job["error"] = job["failed"][0] if job["failed"] else "unknown error"

    threading.Thread(target=work, daemon=True).start()
    return _job_json(job)


def _job(job_id: str) -> dict:
    job = VIDEO_JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="No such video job.")
    return job


def _job_json(job: dict) -> dict:
    with _video_lock:
        return {k: job[k] for k in ("id", "status", "total", "done", "failed", "folder", "folder_name", "seconds",
                                    "error")} | {"videos": list(job["videos"])}


@app.get("/api/video/{job_id}")
def video_status(job_id: str) -> dict:
    return _job_json(_job(job_id))


@app.get("/api/video/{job_id}/{name}.mp4")
def video_file(job_id: str, name: str) -> FileResponse:
    path = _job(job_id)["videos"].get(name)  # only files this job made: no paths from the request
    if path is None:
        raise HTTPException(status_code=404, detail="No such video.")
    return FileResponse(path, media_type="video/mp4")


@app.post("/api/video/{job_id}/open")
def open_video_folder(job_id: str) -> dict:
    open_path(_job(job_id)["folder"])
    return {"ok": True}


# ----- the page ------------------------------------------------------------------------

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
