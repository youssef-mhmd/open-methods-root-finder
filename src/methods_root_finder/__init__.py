"""Open Methods Root Finder: Newton-Raphson and Secant (plus Modified Secant and Bisection) with a web UI."""


def main() -> None:
    """Start the web app (entry point for `uv run main.py` and `uv run methods-root-finder`)."""
    import multiprocessing

    # Video rendering uses worker processes; this keeps them from starting the server again.
    multiprocessing.freeze_support()

    from .web.server import run

    run()
