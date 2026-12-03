import pytest

from methods_root_finder.core.bisection import SAME_SIGN_MESSAGE, bisection
from methods_root_finder.core.parser import parse_function

CUBIC = parse_function("x**3 - 2*x - 5")


def test_finds_cubic_root():
    result = bisection(CUBIC, 2.0, 3.0)
    assert result.converged
    assert result.method == "Bisection"
    # Bisection stops when the midpoint moves < tol %, so its accuracy is about tol % of the root.
    assert result.root == pytest.approx(2.0945514815, abs=1e-5)
    assert bisection(CUBIC, 2.0, 3.0, tol=1e-8, max_iter=100).root == pytest.approx(2.0945514815, abs=1e-8)


def test_interval_order_does_not_matter():
    assert bisection(CUBIC, 3.0, 2.0).root == bisection(CUBIC, 2.0, 3.0).root


def test_iterations_halve_the_bracket():
    result = bisection(CUBIC, 2.0, 3.0)
    first, second = result.iterations[:2]
    assert (first.x_prev, first.x, first.x_next) == (2.0, 3.0, 2.5)
    assert first.fx_prev == pytest.approx(-1.0) and first.fx == pytest.approx(16.0)
    assert first.error is None  # no previous midpoint yet
    assert (second.x_prev, second.x) == (2.0, 2.5)  # root is in the lower half
    assert second.error == pytest.approx(abs((2.25 - 2.5) / 2.25) * 100)


def test_same_sign_fails_with_message():
    result = bisection(CUBIC, 3.0, 4.0)
    assert not result.converged
    assert result.message == SAME_SIGN_MESSAGE


def test_endpoint_already_a_root():
    result = bisection(parse_function("x - 2"), 2.0, 5.0)
    assert result.converged and result.root == 2.0 and result.iterations == []


def test_undefined_endpoint():
    assert bisection(parse_function("log(x)"), -1.0, 2.0).message == "f(x) is undefined at x = -1."
