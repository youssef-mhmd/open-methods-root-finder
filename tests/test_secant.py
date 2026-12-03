import pytest

from methods_root_finder.core.parser import parse_function
from methods_root_finder.core.secant import secant


@pytest.mark.parametrize(
    "text, x_prev, x0, root",
    [
        ("x**3 - 2*x - 5", 2.0, 3.0, 2.0945514815),
        ("exp(-x) - x", 0.0, 1.0, 0.5671432904),
    ],
)
def test_finds_known_roots(text, x_prev, x0, root):
    result = secant(parse_function(text), x_prev, x0)
    assert result.converged
    assert result.method == "Secant"
    assert result.root == pytest.approx(root, abs=1e-7)


def test_records_each_iteration():
    result = secant(parse_function("x**2 - 4"), 1.0, 3.0)
    first = result.iterations[0]
    assert (first.i, first.x_prev, first.x) == (0, 1.0, 3.0)
    assert first.fx_prev == pytest.approx(-3.0)
    assert first.fx == pytest.approx(5.0)
    assert first.dfx is None
    # 3 - 5 * (1 - 3) / (-3 - 5) = 1.75
    assert first.x_next == pytest.approx(1.75)
    second = result.iterations[1]
    assert (second.x_prev, second.x) == (first.x, first.x_next)


def test_equal_function_values_fail_with_message():
    result = secant(parse_function("x**2 - 4"), -1.0, 1.0)
    assert not result.converged
    assert result.message == "Division by zero: f values are equal. Change the initial guesses."


def test_does_not_converge_within_max_iterations():
    result = secant(parse_function("x**3 - 2*x - 5"), 10.0, 20.0, max_iter=2)
    assert not result.converged
    assert result.message == "Did not converge in 2 iterations."


def test_divergence_is_detected():
    result = secant(parse_function("atan(x)"), 5.0, 10.0)
    assert not result.converged
    assert result.message == "Method is diverging."


def test_undefined_at_initial_guess():
    result = secant(parse_function("log(x)"), -2.0, 1.0)
    assert result.message == "f(x) is undefined at x = -2."
