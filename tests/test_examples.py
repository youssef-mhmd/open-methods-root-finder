import pytest

from methods_root_finder.core.bisection import bisection
from methods_root_finder.core.examples import EXAMPLES
from methods_root_finder.core.modified_secant import modified_secant
from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import normalize, parse_function
from methods_root_finder.core.secant import secant


def test_examples_cover_normal_and_failing_cases():
    outcomes = set()
    for ex in EXAMPLES:
        fn = parse_function(ex.function)
        outcomes.add(newton(fn, ex.x0).converged)
        assert ex.x_prev != ex.x0  # secant needs two distinct starting values
    assert outcomes == {True, False}


def test_every_example_has_a_label():
    assert all(ex.label for ex in EXAMPLES)


SOLVERS = {
    "newton": lambda f, ex: newton(f, ex.x0),
    "secant": lambda f, ex: secant(f, ex.x_prev, ex.x0),
    "modsecant": lambda f, ex: modified_secant(f, ex.x0),
    "bisection": lambda f, ex: bisection(f, ex.x_prev, ex.x0),
}
ZERO_PERTURBATION = "Perturbation is zero at x = 0. Use a non-zero initial guess."
NO_BRACKET = "f(a) and f(b) must have opposite signs. Choose an interval around the root."

# Example label -> method -> the root it must reach (to 6 dp), or the exact failure message.
EXPECTED = {
    "Cubic (normal case)": {
        "newton": 2.094551, "secant": 2.094551, "modsecant": 2.094551, "bisection": 2.094551},
    "exp(-x) = x": {
        "newton": 0.567143, "secant": 0.567143, "modsecant": ZERO_PERTURBATION, "bisection": 0.567143},
    "cos(x) = x": {
        "newton": 0.739085, "secant": 0.739085, "modsecant": 0.739085, "bisection": 0.739085},
    "Newton cycles between 0 and 1": {
        "newton": "Did not converge in 50 iterations.", "secant": -1.769292,
        "modsecant": ZERO_PERTURBATION, "bisection": NO_BRACKET},
    "Newton diverges": {
        "newton": "Method is diverging.", "secant": 0.0,
        "modsecant": "Division by zero: f values are equal. Change the initial guess or δ.",
        "bisection": NO_BRACKET},
    "Zero derivative at x0": {
        "newton": "Derivative is zero at x = 0. Try a different initial guess.", "secant": 2.0,
        "modsecant": ZERO_PERTURBATION, "bisection": NO_BRACKET},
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
    expected = EXPECTED[ex.label][method]
    if isinstance(expected, str):
        assert not result.converged
        assert result.message == expected
    else:
        assert result.converged, result.message
        # Bisection's accuracy follows its tolerance, so it gets a looser bound.
        assert result.root == pytest.approx(expected, abs=1e-5 if method == "bisection" else 1e-6)
