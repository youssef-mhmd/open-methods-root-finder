"""Make videos of your own f(x) and parameters from the command line.

    uv run methods-root-finder-video "cos x = x" --x0 1
    uv run methods-root-finder-video "x^3 - 2x - 5" -m all --x0 3 --x1 1
    uv run methods-root-finder-video "e^-x - x" -m secant bisection --quality high --open

f(x) is typed as in the app (x², √x, |x|, sin x, cos x = x, ...). When --x0 or --x1 is left out,
the first sign change in the --scan interval is used, like the app's "Suggest guesses" button.
The app's "Make Video" button does the same with the form's inputs.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

from ..core._common import DEFAULT_MAX_ITER, DEFAULT_TOL
from ..core.analysis import find_sign_changes
from ..core.modified_secant import DEFAULT_DELTA
from ..core.parser import ParseError, parse_function
from .problem import Problem
from .render import DEFAULT_SPEED, QUALITY, SCENES, make_videos

ALL = list(SCENES)
NEEDS_X1 = {"secant", "bisection", "compare", "order"}


def pick_guesses(args: argparse.Namespace, func, methods: list[str]) -> tuple[float, float]:
    """x0 and x(-1) from the arguments, filling gaps from the first sign change in the scan."""
    if args.x0 is not None and args.x1 is not None:
        return args.x0, args.x1
    if args.x0 is not None and not NEEDS_X1 & set(methods):
        return args.x0, args.x0 - 1.0  # x(-1) is not used
    brackets = find_sign_changes(func, *args.scan)
    if brackets:
        a, b = brackets[0]
        x0 = args.x0 if args.x0 is not None else b
        x1 = args.x1 if args.x1 is not None else (a if args.x0 is None else x0 - 1.0)
        print(f"Using x0 = {x0:.6g}, x(-1) / a = {x1:.6g} (first sign change in [{args.scan[0]:g}, {args.scan[1]:g}])")
        return x0, x1
    if args.x0 is None:
        sys.exit(f"No sign change in [{args.scan[0]:g}, {args.scan[1]:g}]: give --x0 (and --x1), or widen --scan.")
    return args.x0, args.x0 - 1.0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="methods-root-finder-video", description=__doc__.split("\n\n")[0],
                                 epilog="methods: " + ", ".join(ALL) + ", all")
    ap.add_argument("function", help='f(x), e.g. "x^3 - 2x - 5" or "cos x = x"')
    ap.add_argument("-m", "--method", nargs="+", default=["newton"], choices=ALL + ["all"], metavar="METHOD",
                    help="one or more of: " + ", ".join(ALL) + ", all (default: newton)")
    ap.add_argument("--x0", type=float, help="x0 (b for Bisection)")
    ap.add_argument("--x1", "--x-prev", "-a", dest="x1", type=float, help="x(-1) for Secant, a for Bisection")
    ap.add_argument("--derivative", help="f'(x) to use instead of the automatic one")
    ap.add_argument("--delta", type=float, default=DEFAULT_DELTA, help=f"Modified Secant δ (default {DEFAULT_DELTA})")
    ap.add_argument("--tol", type=float, default=DEFAULT_TOL, help=f"tolerance in %% (default {DEFAULT_TOL})")
    ap.add_argument("--max-iter", type=int, default=DEFAULT_MAX_ITER, help=f"default {DEFAULT_MAX_ITER}")
    ap.add_argument("--scan", type=float, nargs=2, default=(-10.0, 10.0), metavar=("FROM", "TO"),
                    help="interval for the auto-guess scan and for missing --x0/--x1 (default -10 10)")
    ap.add_argument("-q", "--quality", choices=QUALITY, default="low",
                    help="low 480p (fastest, default), medium 720p, high 1080p")
    ap.add_argument("--speed", type=float, default=DEFAULT_SPEED,
                    help=f"playback speed, 1 = the demo pace (default {DEFAULT_SPEED})")
    ap.add_argument("-o", "--out", default="videos", help="output folder (default: videos)")
    ap.add_argument("--open", action="store_true", help="open the videos when they are done")
    return ap.parse_args(argv)


def open_file(path: str) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - opening the user's own video
    else:
        subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", path], check=False)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        func = parse_function(args.function, derivative=args.derivative)
    except ParseError as exc:
        sys.exit(f"{exc}\n{exc.hint}" if exc.hint else str(exc))
    if args.delta <= 0:
        sys.exit("--delta must be positive, e.g. 0.01.")
    if args.speed <= 0:
        sys.exit("--speed must be positive.")
    methods = ALL if "all" in args.method else list(dict.fromkeys(args.method))
    x0, x1 = pick_guesses(args, func, methods)
    problem = Problem(args.function, x0=x0, x_prev=x1, delta=args.delta, tol=args.tol, max_iter=args.max_iter,
                      scan=tuple(args.scan), derivative=args.derivative)

    start = time.perf_counter()
    print(f"Rendering {len(methods)} video{'s' if len(methods) > 1 else ''} at {args.quality} quality...")

    def report(video: str, path: str | None, error: str | None) -> None:
        print(f"  {video}: {path}" if path else f"  {video}: failed ({error})")

    done = make_videos(methods, problem, args.out, args.quality, args.speed, on_result=report)
    print(f"Done in {time.perf_counter() - start:.1f} s.")
    if args.open:
        for path in done.values():
            open_file(path)
    if len(done) < len(methods):
        sys.exit(1)


if __name__ == "__main__":
    main()
