import pytest

from methods_root_finder.core.modified_secant import modified_secant
from methods_root_finder.core.parser import parse_function


@pytest.mark.parametrize(
    "text, x0, root",
    [("x**3 - 2*x - 5", 2.0, 2.0945514815), ("exp(-x) - x", 1.0, 0.5671432904), ("cos(x) - x", 1.0, 0.7390851332)],
)
def test_finds_known_roots(text, x0, root):
    result = modified_secant(parse_function(text), x0)
    assert result.converged
    assert result.method == "Modified Secant"
    assert result.root == pytest.approx(root, abs=1e-7)


def test_first_step_uses_the_perturbation_formula():
    # x1 = x0 - d*x0*f(x0) / (f(x0 + d*x0) - f(x0)), with f = x^2 - 4, x0 = 3, d = 0.01
    result = modified_secant(parse_function("x**2 - 4"), 3.0, delta=0.01)
    first = result.iterations[0]
    expected = 3.0 - 0.03 * 5.0 / ((3.03**2 - 4) - 5.0)
    assert first.x_next == pytest.approx(expected)
    assert first.dfx == pytest.approx(((3.03**2 - 4) - 5.0) / 0.03)  # slope estimate shown in the table


def test_zero_initial_guess_has_no_perturbation():
    result = modified_secant(parse_function("x - 1"), 0.0)
    assert not result.converged
    assert result.message == "Perturbation is zero at x = 0. Use a non-zero initial guess."


def test_rejects_non_positive_delta():
    with pytest.raises(ValueError):
        modified_secant(parse_function("x - 1"), 1.0, delta=0.0)
