"""Cross-check against SciPy (PRD bonus 12). Skipped when SciPy is not installed."""

import pytest

from methods_root_finder.core.modified_secant import modified_secant
from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import parse_function
from methods_root_finder.core.secant import secant

optimize = pytest.importorskip("scipy.optimize")

CASES = [("x**3 - 2*x - 5", 2.0, 3.0), ("exp(-x) - x", 0.0, 1.0), ("cos(x) - x", 1.0, 0.5), ("x**2 - 2", 1.0, 2.0)]


@pytest.mark.parametrize("text, x0, x1", CASES)
def test_newton_matches_scipy(text, x0, x1):
    fn = parse_function(text)
    expected = optimize.newton(fn.f, x0, fprime=fn.df)
    assert newton(fn, x0).root == pytest.approx(expected, abs=1e-7)


@pytest.mark.parametrize("text, x0, x1", CASES)
def test_secant_matches_scipy(text, x0, x1):
    fn = parse_function(text)
    expected = optimize.newton(fn.f, x0, x1=x1)
    assert secant(fn, x0, x1).root == pytest.approx(expected, abs=1e-7)


@pytest.mark.parametrize("text, x0, x1", CASES)
def test_modified_secant_matches_brentq(text, x0, x1):
    fn = parse_function(text)
    lo, hi = sorted((x0, x1))
    while fn.f(lo) * fn.f(hi) > 0:  # widen until the root is bracketed
        lo, hi = lo - 1, hi + 1
    expected = optimize.brentq(fn.f, lo, hi)
    assert modified_secant(fn, x1).root == pytest.approx(expected, abs=1e-6)
