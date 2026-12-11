"""Numerical Methods: a web app for interpolation, root finding, integration, linear systems,
LU decomposition and curve fitting."""


def main() -> None:
    """Start the web app (entry point for `uv run main.py` and `uv run methods-root-finder`)."""
    from .web.server import run

    run()
