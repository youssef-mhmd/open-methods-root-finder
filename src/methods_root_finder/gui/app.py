"""Main window: inputs and result summary on the left, plot and tables on the right (PRD 11)."""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, ttk

from ..animation.problem import Problem
from ..animation.render import APP_METHODS, make_videos, manim_available

from ..core.analysis import convergence_order, truncate
from ..core.bisection import bisection
from ..core.modified_secant import modified_secant
from ..core.newton import newton
from ..core.parser import ParseError
from ..core.result import Result
from ..core.secant import secant
from ..utils.export import save_plot, write_csv, write_report
from ..utils.formatting import fmt
from . import theme
from .compare_panel import ComparePanel
from .input_panel import InputError, InputPanel, SolveInputs
from .plot_panel import PlotPanel
from .table_panel import TablePanel

TITLE = "Open Methods Root Finder"
PLAY_DELAY_MS = 700  # pause between animated steps
VIDEO_POLL_MS = 200  # how often the window checks on a video render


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
        pass  # nothing to open it with: the status line still shows where it is


def run_methods(inputs: SolveInputs) -> list[Result]:
    """Run every method the chosen option asks for, in a fixed order."""
    m, f = inputs.method, inputs.func
    common = {"tol": inputs.tol, "max_iter": inputs.max_iter}
    results: list[Result] = []
    if m in ("newton", "both", "all"):
        results.append(newton(f, inputs.x0, **common))
    if m in ("secant", "both", "all"):
        assert inputs.x_prev is not None
        results.append(secant(f, inputs.x_prev, inputs.x0, **common))
    if m in ("modsecant", "all"):
        results.append(modified_secant(f, inputs.x0, delta=inputs.delta, **common))
    if m in ("bisection", "all"):
        assert inputs.x_prev is not None
        results.append(bisection(f, inputs.x_prev, inputs.x0, **common))
    return results


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.last_results: list[Result] = []  # what is on screen (truncated in step mode)
        self._last_inputs: SolveInputs | None = None
        self._in_progress: list[bool] = []  # per result: still being stepped through
        # Step mode: the full results being revealed, the inputs they belong to, and how far we are.
        self._step_full: list[Result] | None = None
        self._step_key: tuple | None = None
        self._step_count = 0
        self.playing = False
        self._play_job: str | None = None
        # Video rendering runs on a worker thread; results come back through a queue.
        self._video_thread: threading.Thread | None = None
        self._video_failed: list[str] = []
        self.video_paths: list[str] = []

        root.title(TITLE)
        root.minsize(1000, 650)
        root.geometry("1280x820")
        theme.set_current(theme.LIGHT)
        theme.apply_ttk(root)

        top = ttk.Frame(root, padding=(8, 6, 8, 0))
        top.pack(fill="x")
        ttk.Label(top, text=TITLE, font=("TkDefaultFont", 13, "bold")).pack(side="left")
        self.dark_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Dark mode", variable=self.dark_var, command=self.toggle_theme).pack(side="right")
        ttk.Label(top, text="Enter: Solve   Ctrl+S: Export CSV   Ctrl+L: Clear", style="Muted.TLabel").pack(
            side="right", padx=12
        )

        panes = ttk.PanedWindow(root, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=6, pady=6)

        left = ttk.Frame(panes, width=350)
        self.input_panel = InputPanel(
            left, on_solve=self.solve, on_clear=self.clear, on_step=self.next_step, on_play=self.toggle_play,
            on_video=self.make_video,
        )
        self.input_panel.pack(fill="x")
        summary_box = ttk.LabelFrame(left, text="Result", padding=(8, 4, 4, 8))
        summary_box.pack(fill="both", expand=True, pady=(8, 0))
        self.summary_var = tk.StringVar()
        # A read-only Text with a scrollbar, so the summary of four methods never gets cut off.
        summary_scroll = ttk.Scrollbar(summary_box, orient="vertical")
        summary_scroll.pack(side="right", fill="y")
        self.summary_label = tk.Text(summary_box, wrap="word", height=8, width=36, relief="flat", borderwidth=0,
                                     highlightthickness=0, cursor="arrow", yscrollcommand=summary_scroll.set)
        self.summary_label.pack(side="left", fill="both", expand=True)
        summary_scroll.configure(command=self.summary_label.yview)
        self._style_summary()
        self.summary_var.trace_add("write", lambda *_: self._show_summary_text())
        panes.add(left, weight=0)

        right = ttk.PanedWindow(panes, orient="vertical")
        self.plot_panel = PlotPanel(right)
        right.add(self.plot_panel, weight=3)

        bottom = ttk.Frame(right)
        # Packed first at the bottom so it keeps its space when the pane is short.
        export_bar = ttk.Frame(bottom)
        export_bar.pack(side="bottom", fill="x", pady=(4, 0))
        self.bottom_tabs = ttk.Notebook(bottom)
        self.bottom_tabs.pack(fill="both", expand=True)
        self.table_panel = TablePanel(self.bottom_tabs, on_decimals_change=self._decimals_changed)
        self.bottom_tabs.add(self.table_panel, text="Iterations")
        self.compare_panel = ComparePanel(self.bottom_tabs)
        self.bottom_tabs.add(self.compare_panel, text="Comparison")
        self.bottom_tabs.add(self.compare_panel.discussion, text="Discussion")

        ttk.Button(export_bar, text="Export CSV", command=self.export_csv).pack(side="left")
        ttk.Button(export_bar, text="Save Plot", command=self.save_plot).pack(side="left", padx=4)
        ttk.Button(export_bar, text="Report PDF", command=self.export_report).pack(side="left")
        self.export_status_var = tk.StringVar()
        self.export_status = ttk.Label(export_bar, textvariable=self.export_status_var)
        self.export_status.pack(side="left", padx=8)
        right.add(bottom, weight=2)
        panes.add(right, weight=1)

        # Keyboard shortcuts (PRD bonus 9); "break" stops the key reaching the focused widget.
        root.bind("<Return>", lambda _e: (self.solve(), "break")[1])
        for key in ("<Control-s>", "<Control-S>"):
            root.bind(key, lambda _e: (self.export_csv(), "break")[1])
        for key in ("<Control-l>", "<Control-L>"):
            root.bind(key, lambda _e: (self.clear(), "break")[1])
        self.input_panel.function_entry.focus_set()

    # ----- solving ----------------------------------------------------------------------

    def solve(self) -> None:
        """Read the inputs, run the chosen method(s) and refresh every panel."""
        self.stop_play()
        self._reset_steps()
        inputs = self._read_inputs()
        if inputs is None:
            return
        results = run_methods(inputs)
        self._display(inputs, results, [False] * len(results))

    def next_step(self) -> bool:
        """Show one more iteration of each method (PRD bonus 1). Returns True when all are shown."""
        inputs = self._read_inputs()
        if inputs is None:
            self.stop_play()
            return True
        if self._step_full is None or inputs.key() != self._step_key:
            self._step_full = run_methods(inputs)
            self._step_key = inputs.key()
            self._step_count = 0
        total = max((len(r.iterations) for r in self._step_full), default=0)
        self._step_count = min(self._step_count + 1, max(total, 1))
        shown = [truncate(r, self._step_count) for r in self._step_full]
        self._display(inputs, shown, [s is not r for s, r in zip(shown, self._step_full)])
        return self._step_count >= total

    def toggle_play(self) -> None:
        """Start or pause the animation: one step every PLAY_DELAY_MS (PRD bonus 2)."""
        if self.playing:
            self.stop_play()
            return
        if self._step_full is not None and not any(self._in_progress):
            self._reset_steps()  # the last run is fully shown: replay it from the start
        self.playing = True
        self.input_panel.play_button.configure(text="⏸ Pause")
        self._play_tick()

    def _play_tick(self) -> None:
        if self._play_job is not None:
            self.root.after_cancel(self._play_job)
            self._play_job = None
        if not self.playing:
            return
        if self.next_step():
            self.stop_play()
        else:
            self._play_job = self.root.after(PLAY_DELAY_MS, self._play_tick)

    def stop_play(self) -> None:
        self.playing = False
        if self._play_job is not None:
            self.root.after_cancel(self._play_job)
            self._play_job = None
        self.input_panel.play_button.configure(text="▶ Play")

    def _reset_steps(self) -> None:
        self._step_full, self._step_key, self._step_count = None, None, 0

    def _read_inputs(self) -> SolveInputs | None:
        try:
            return self.input_panel.read()
        except (ParseError, InputError) as exc:
            self._show_error(str(exc))
            return None

    def _display(self, inputs: SolveInputs, results: list[Result], in_progress: list[bool]) -> None:
        self.last_results = results
        self._last_inputs = inputs
        self._in_progress = in_progress
        self.table_panel.show(results)
        self.compare_panel.show(results, self.table_panel.decimals)
        self.export_status_var.set("")
        self._render_summary()
        starts = [inputs.x0] + ([inputs.x_prev] if inputs.x_prev is not None else [])
        try:
            self.plot_panel.draw(inputs.func, results, starts)
        except Exception as exc:  # a plotting problem must never take the app down
            self.plot_panel.clear()
            self.summary_var.set(self.summary_var.get() + f"\n\n(Plot unavailable: {exc})")

    def clear(self) -> None:
        self.stop_play()
        self._reset_steps()
        self.last_results = []
        self._last_inputs = None
        self.input_panel.reset()
        self._clear_outputs()
        self.summary_var.set("")

    def _clear_outputs(self) -> None:
        self.table_panel.clear()
        self.compare_panel.clear()
        self.plot_panel.clear()
        self.export_status_var.set("")

    # ----- Manim videos -----------------------------------------------------------------

    def video_problem(self, inputs: SolveInputs) -> Problem:
        """The form's inputs as an animation Problem (the text exactly as typed, for the title)."""
        panel = self.input_panel
        derivative = panel.derivative_var.get() if panel.edit_derivative_var.get() else None
        x_prev = inputs.x_prev if inputs.x_prev is not None else inputs.x0 - 1.0
        return Problem(panel.function_var.get().strip(), x0=inputs.x0, x_prev=x_prev, delta=inputs.delta,
                       tol=inputs.tol, max_iter=inputs.max_iter, scan=panel.scan_interval(), derivative=derivative)

    def make_video(self, out_dir: str | Path | None = None, open_when_done: bool = True) -> threading.Thread | None:
        """Render videos of the current inputs in the background; returns the worker thread.

        Videos go to Videos/Open Methods Root Finder/<date time>/ unless ``out_dir`` is given.
        """
        if self._video_thread is not None and self._video_thread.is_alive():
            return None
        inputs = self._read_inputs()
        if inputs is None:
            return None
        if not manim_available():
            self._set_video_status("Video needs Manim. Install it with: uv sync", theme.current().error)
            return None
        videos = APP_METHODS[inputs.method]
        problem = self.video_problem(inputs)
        folder = Path(out_dir) if out_dir is not None else default_video_dir()
        quality = self.input_panel.video_quality()
        self.input_panel.video_button.configure(state="disabled")
        noun = "video" if len(videos) == 1 else "videos"
        self._set_video_status(f"Rendering {len(videos)} {noun}…", theme.current().fg)
        self._video_started = time.perf_counter()
        self._video_events: queue.Queue = queue.Queue()

        def work() -> None:
            try:
                done = make_videos(videos, problem, folder, quality,
                                   on_result=lambda v, p, e: self._video_events.put(("one", v, p, e)))
                self._video_events.put(("done", done, str(folder), None))
            except Exception as exc:  # e.g. the process pool could not start
                self._video_events.put(("done", {}, str(folder), f"{type(exc).__name__}: {exc}"))

        self._video_total, self._video_count = len(videos), 0
        self._video_open = open_when_done
        self._video_thread = threading.Thread(target=work, daemon=True)
        self._video_thread.start()
        self.root.after(VIDEO_POLL_MS, self._poll_video)
        return self._video_thread

    def _poll_video(self) -> None:
        """Show progress from the render thread (Tk may only be touched from this thread)."""
        try:
            while True:
                kind, a, b, error = self._video_events.get_nowait()
                if kind == "one":
                    self._video_count += 1
                    if error:
                        self._video_failed.append(f"{a}: {error}")
                    self._set_video_status(f"Rendering… {self._video_count} of {self._video_total} done",
                                           theme.current().fg)
                else:
                    self._video_finished(a, b, error)
                    return
        except queue.Empty:
            pass
        self.root.after(VIDEO_POLL_MS, self._poll_video)

    def _video_finished(self, done: dict[str, str], folder: str, error: str | None) -> None:
        self.input_panel.video_button.configure(state="normal")
        self.video_paths = list(done.values())
        seconds = time.perf_counter() - self._video_started
        failed, self._video_failed = self._video_failed, []
        if error or not done:
            reason = error or (failed[0] if failed else "unknown error")
            self._set_video_status(f"Video failed: {reason}", theme.current().error)
            return
        noun = "video" if len(done) == 1 else "videos"
        text = f"Saved {len(done)} {noun} in {seconds:.0f} s to {Path(folder).name}"
        if failed:
            text += f" ({len(failed)} failed)"
        self._set_video_status(text, theme.current().ok)
        self.video_folder = folder
        self.input_panel.open_videos_button.configure(command=lambda: open_path(folder))
        self.input_panel.open_videos_button.pack(side="left")
        if self._video_open:
            open_path(self.video_paths[0] if len(done) == 1 else folder)

    def _set_video_status(self, text: str, color: str) -> None:
        self.input_panel.video_status_var.set(text)
        self.input_panel.video_status.configure(foreground=color)

    # ----- theme (PRD bonus 8) ----------------------------------------------------------

    def toggle_theme(self) -> None:
        theme.set_current(theme.DARK if self.dark_var.get() else theme.LIGHT)
        theme.apply_ttk(self.root)
        self.table_panel.refresh()
        self.compare_panel.refresh(self.table_panel.decimals)
        self.plot_panel.redraw()
        self._style_summary()
        self._render_summary()

    # ----- export (PRD 6.6, bonus 10) ---------------------------------------------------

    def export_csv(self, path: str | Path | None = None) -> None:
        """Save the iteration table(s) to CSV; asks for a file name when path is None."""
        self._export(path, "Export iteration table", ".csv", "CSV files", "iterations.csv",
                     lambda p: write_csv(self.last_results, p))

    def save_plot(self, path: str | Path | None = None) -> None:
        """Save the function plot as PNG; asks for a file name when path is None."""
        self._export(path, "Save plot", ".png", "PNG images", "plot.png",
                     lambda p: save_plot(self.plot_panel.figure, p))

    def export_report(self, path: str | Path | None = None) -> None:
        """Save inputs, summary, plots and tables as one PDF; asks for a file name when path is None."""
        def write(p: str | Path) -> None:
            assert self._last_inputs is not None
            figures = [self.plot_panel.figure, self.compare_panel.figure]
            write_report(p, self._last_inputs.describe(), self.last_results, figures, self.table_panel.decimals)

        self._export(path, "Save report", ".pdf", "PDF files", "report.pdf", write)

    def _export(
        self, path: str | Path | None, title: str, ext: str, kind: str, initial: str,
        write: Callable[[str | Path], None],
    ) -> None:
        if not self.last_results:
            self._set_export_status("Nothing to export yet. Press Solve first.", theme.current().error)
            return
        if path is None:
            path = filedialog.asksaveasfilename(
                parent=self.root, title=title, defaultextension=ext,
                filetypes=[(kind, f"*{ext}")], initialfile=initial,
            )
            if not path:
                return
        try:
            write(path)
        except (OSError, ValueError) as exc:  # e.g. folder missing, file open in Excel
            self._set_export_status(f"Could not save: {exc}", theme.current().error)
        else:
            self._set_export_status(f"Saved to {path}", theme.current().ok)

    def _set_export_status(self, text: str, color: str) -> None:
        self.export_status_var.set(text)
        self.export_status.configure(foreground=color)

    # ----- summary ----------------------------------------------------------------------

    def _decimals_changed(self) -> None:
        self.compare_panel.refresh(self.table_panel.decimals)
        self._render_summary()

    def _show_error(self, message: str) -> None:
        self.last_results = []
        self._last_inputs = None
        self._in_progress = []
        self._clear_outputs()
        self.summary_var.set(message)
        self.summary_label.configure(foreground=theme.current().error)

    def _style_summary(self) -> None:
        p = theme.current()
        self.summary_label.configure(background=p.bg, foreground=p.fg, selectbackground=p.select,
                                     font="TkDefaultFont", padx=2, pady=2)

    def _show_summary_text(self) -> None:
        box = self.summary_label
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", self.summary_var.get())
        box.configure(state="disabled")
        box.yview_moveto(0)

    def _render_summary(self) -> None:
        if not self.last_results or self._last_inputs is None:
            return
        d = self.table_panel.decimals
        blocks = []
        for r, stepping in zip(self.last_results, self._in_progress or [False] * len(self.last_results)):
            status = "in progress" if stepping else ("converged" if r.converged else "failed")
            lines = [f"{r.method}: {status}", r.message]
            if not stepping and r.message.startswith("Did not converge"):
                lines.append("Tip: raise Max iterations, start closer to the root (see the plot), "
                             "or use Suggest to find starting values.")
            if r.root is not None:
                lines.append(f"root = {fmt(r.root, d)}")
                try:
                    lines.append(f"f(root) = {fmt(self._last_inputs.func.f(r.root), d)}")
                except ArithmeticError:
                    pass
            lines.append(f"iterations = {len(r.iterations)}")
            if r.iterations:
                lines.append(f"final error = {fmt(r.iterations[-1].error, d)} %")
            order = convergence_order(r)
            if order is not None and not stepping:
                lines.append(f"order p ≈ {order:.3f}")
            blocks.append("\n".join(lines))
        self.summary_var.set("\n\n".join(blocks))
        p = theme.current()
        if any(self._in_progress):
            color = p.fg
        else:
            color = p.ok if all(r.converged for r in self.last_results) else p.error
        self.summary_label.configure(foreground=color)
