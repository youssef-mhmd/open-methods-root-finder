import pytest

from methods_root_finder.core.bisection import bisection
from methods_root_finder.core.examples import EXAMPLES
from methods_root_finder.core.modified_secant import modified_secant
from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import normalize, parse_function
from methods_root_finder.core.secant import secant


def test_examples_have_valid_starting_values():
    for ex in EXAMPLES:
        assert ex.x_prev != ex.x0  # secant needs two distinct starting values
        assert ex.x0 != 0  # Modified Secant's step is δ·x0
        fn = parse_function(ex.function)
        assert fn.f(ex.x_prev) * fn.f(ex.x0) < 0  # [x(-1), x0] brackets the root for Bisection


def test_every_example_has_a_label():
    assert all(ex.label for ex in EXAMPLES)


SOLVERS = {
    "newton": lambda f, ex: newton(f, ex.x0),
    "secant": lambda f, ex: secant(f, ex.x_prev, ex.x0),
    "modsecant": lambda f, ex: modified_secant(f, ex.x0),
    "bisection": lambda f, ex: bisection(f, ex.x_prev, ex.x0),
}
# Example label -> the root every method must reach (to 6 dp; Bisection to its tolerance).
EXPECTED = {
    "Cubic (normal case)": 2.094551,
    "exp(-x) = x": 0.567143,
    "cos(x) = x": 0.739085,
    "Square root of 2": 1.414214,
    "ln(x) = 1 (finds e)": 2.718282,
    "Cubic with a negative root": -1.769292,
    "atan(x) = 0": 0.0,
    "Quadratic (root at 3)": 3.0,
}


def test_expected_table_covers_every_example():
    assert set(EXPECTED) == {ex.label for ex in EXAMPLES}


@pytest.mark.parametrize("ex", EXAMPLES, ids=lambda ex: ex.label)
def test_friendly_input_leaves_example_text_unchanged(ex):
    assert normalize(ex.function) == ex.function


@pytest.mark.parametrize("method", SOLVERS)
@pytest.mark.parametrize("ex", EXAMPLES, ids=lambda ex: ex.label)
def test_every_example_with_every_method(ex, method):
    result = SOLVERS[method](parse_function(ex.function), ex)
    assert result.converged, result.message
    # Bisection's accuracy follows its tolerance, so it gets a looser bound.
    assert result.root == pytest.approx(EXPECTED[ex.label], abs=1e-5 if method == "bisection" else 1e-6)
