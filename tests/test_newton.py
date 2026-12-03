import pytest

from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import parse_function


@pytest.mark.parametrize(
    "text, x0, root",
    [
        ("x**3 - 2*x - 5", 2.0, 2.0945514815),
        ("exp(-x) - x", 0.0, 0.5671432904),
        ("cos(x) - x", 1.0, 0.7390851332),
    ],
)
def test_finds_known_roots(text, x0, root):
    result = newton(parse_function(text), x0)
    assert result.converged
    assert result.method == "Newton-Raphson"
    assert result.root == pytest.approx(root, abs=1e-7)
    assert result.message == f"Converged in {len(result.iterations)} iterations."


def test_records_each_iteration():
    result = newton(parse_function("x**3 - 2*x - 5"), 2.0)
    first = result.iterations[0]
    assert first.i == 0
    assert first.x == 2.0
    assert first.fx == pytest.approx(-1.0)
    assert first.dfx == pytest.approx(10.0)
    assert first.x_next == pytest.approx(2.1)
    assert first.error == pytest.approx(abs((2.1 - 2.0) / 2.1) * 100)
    assert first.x_prev is None and first.fx_prev is None
    for prev, cur in zip(result.iterations, result.iterations[1:]):
        assert cur.x == prev.x_next
        assert cur.i == prev.i + 1


def test_zero_derivative_fails_with_message():
    result = newton(parse_function("x**2 - 4"), 0.0)
    assert not result.converged
    assert result.root is None
    assert result.message == "Derivative is zero at x = 0. Try a different initial guess."


def test_cycling_does_not_converge():
    result = newton(parse_function("x**3 - 2*x + 2"), 0.0, max_iter=50)
    assert not result.converged
    assert result.message == "Did not converge in 50 iterations."
    assert len(result.iterations) == 50


def test_divergence_is_detected():
    result = newton(parse_function("atan(x)"), 1.5)
    assert not result.converged
    assert result.message == "Method is diverging."


def test_undefined_at_initial_guess():
    result = newton(parse_function("log(x)"), -1.0)
    assert not result.converged
    assert result.message == "f(x) is undefined at x = -1."


def test_stops_when_f_is_tiny_even_if_tolerance_is_strict():
    # Root at 0: relative error is undefined there, so the |f| rule must stop it.
    result = newton(parse_function("x"), 1.0, tol=0.0)
    assert result.converged
    assert result.root == 0.0


def test_elapsed_time_is_recorded():
    result = newton(parse_function("x - 1"), 0.0)
    assert result.elapsed_ms >= 0.0


@pytest.mark.parametrize("kwargs", [{"tol": -1.0}, {"max_iter": 0}])
def test_rejects_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        newton(parse_function("x - 1"), 0.0, **kwargs)
