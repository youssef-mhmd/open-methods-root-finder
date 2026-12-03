"""Render videos for a Problem: the shared engine of the "Make Video" button and the command line.

Each video renders in its own process (Manim keeps global state, and the processes run in
parallel). Only the problem settings cross the process boundary, so this works from the
PyInstaller exe as well, provided the entry point calls multiprocessing.freeze_support().
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from .problem import Problem

# Video name -> scene class in scenes.py
SCENES = {
    "newton": "NewtonRaphson",
    "secant": "Secant",
    "modsecant": "ModifiedSecant",
    "bisection": "Bisection",
    "compare": "Comparison",
    "order": "ConvergenceOrder",
    "autoguess": "AutoGuess",
}
QUALITY = {"low": "low_quality", "medium": "medium_quality", "high": "high_quality"}  # 480p15, 720p30, 1080p60
QUALITY_LABELS = {"low": "Fast (480p)", "medium": "Medium (720p)", "high": "High (1080p)"}
DEFAULT_SPEED = 1.5

# The app's method option -> the videos it makes
APP_METHODS = {
    "newton": ["newton"],
    "secant": ["secant"],
    "modsecant": ["modsecant"],
    "bisection": ["bisection"],
    "both": ["newton", "secant", "compare"],
    "all": ["newton", "secant", "modsecant", "bisection", "compare", "order"],
}

OnResult = Callable[[str, str | None, str | None], None]  # (video, path or None, error or None)


def manim_available() -> bool:
    try:
        import manim  # noqa: F401
    except Exception:  # ImportError, or a broken native library
        return False
    return True


def render(video: str, problem: Problem, quality: str, speed: float, out_dir: str) -> str:
    """Render one video to out_dir/<video>.mp4 and return its path. Runs in a worker process."""
    from manim import tempconfig

    from . import scenes

    base = getattr(scenes, SCENES[video])
    attrs: dict[str, object] = {"problem": problem, "speed": speed}
    if video == "modsecant":
        attrs["note"] = None  # the demo's "δ enlarged" note does not apply to the user's δ
    scene_cls = type(base.__name__, (base,), attrs)
    with tempfile.TemporaryDirectory() as tmp, tempconfig({
        "quality": QUALITY[quality],
        "media_dir": tmp,  # per process: parallel renders would clash on the shared text cache
        "video_dir": out_dir,
        "partial_movie_dir": str(Path(tmp) / "{scene_name}"),
        "output_file": video,
        "disable_caching": True,
        "progress_bar": "none",
        "verbosity": "ERROR",
    }):
        scene_cls().render()
    return str(Path(out_dir) / f"{video}.mp4")


def make_videos(videos: list[str], problem: Problem, out_dir: str | Path, quality: str = "low",
                speed: float = DEFAULT_SPEED, on_result: OnResult | None = None) -> dict[str, str]:
    """Render the videos in parallel. Returns {video: path} for the ones that succeeded.

    ``on_result`` is called as each video finishes (or fails), from the calling thread.
    """
    unknown = [v for v in videos if v not in SCENES]
    if unknown:
        raise ValueError(f"unknown video {unknown[0]!r}; choose from {', '.join(SCENES)}")
    if quality not in QUALITY:
        raise ValueError(f"unknown quality {quality!r}; choose from {', '.join(QUALITY)}")
    out = str(Path(out_dir).resolve())
    os.makedirs(out, exist_ok=True)
    done: dict[str, str] = {}
    with ProcessPoolExecutor(max_workers=min(len(videos), os.cpu_count() or 1)) as pool:
        jobs = {pool.submit(render, v, problem, quality, speed, out): v for v in videos}
        for job in as_completed(jobs):
            video = jobs[job]
            try:
                path = job.result()
            except Exception as exc:  # report it and keep the other videos
                if on_result:
                    on_result(video, None, f"{type(exc).__name__}: {exc}")
                continue
            done[video] = path
            if on_result:
                on_result(video, path, None)
    return done
