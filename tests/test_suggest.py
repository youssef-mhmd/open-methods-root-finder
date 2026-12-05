import pytest

from methods_root_finder.core.bisection import bisection
from methods_root_finder.core.modified_secant import modified_secant
from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import parse_function
from methods_root_finder.core.secant import secant
from methods_root_finder.core.suggest import suggest_settings

# Functions a student might type; the suggestion must make all four methods converge.
FUNCTIONS = [
    "x**3 - 2*x - 5", "x**3 - 2*x + 2", "atan(x)", "x**2 - 4", "exp(x) - 5", "tan(x) - x",
    "log(x) + x", "sin(x)", "1/x - 2", "x**3 - 6*x**2 + 11*x - 6", "sqrt(x) - 3", "cos(x) - x",
    "exp(-x) - x", "x**10 - 1", "x*exp(x) - 2", "x - 500",
]


@pytest.mark.parametrize("text", FUNCTIONS)
def test_suggestion_makes_every_method_converge(text):
    f = parse_function(text)
    tip = suggest_settings(f)
    assert tip.x0 is not None and tip.x0 != 0 and tip.x_prev != tip.x0
    results = [
        newton(f, tip.x0, max_iter=tip.max_iter),
        secant(f, tip.x_prev, tip.x0, max_iter=tip.max_iter),
        modified_secant(f, tip.x0, max_iter=tip.max_iter),
        bisection(f, tip.x_prev, tip.x0, max_iter=tip.max_iter),
    ]
    root = tip.roots[tip.index]
    for r in results:
        assert r.converged, (r.method, r.message)
        assert r.root == pytest.approx(root, abs=1e-3 * max(1.0, abs(root)))


def test_prefers_round_interval():
    tip = suggest_settings(parse_function("x**3 - 2*x - 5"))
    assert sorted((tip.x_prev, tip.x0)) == [2.0, 3.0]


def test_root_is_never_the_midpoint():
    tip = suggest_settings(parse_function("x**2 - 4"))
    assert (tip.x_prev + tip.x0) / 2 != pytest.approx(tip.roots[tip.index])


def test_poles_are_not_roots():
    roots = suggest_settings(parse_function("tan(x) - x")).roots
    assert all(abs(abs(r) - 1.5708) > 0.01 and abs(abs(r) - 4.7124) > 0.01 for r in roots)


def test_nearest_root_to_zero_first_and_index_cycles():
    f = parse_function("x**3 - 6*x**2 + 11*x - 6")
    assert [round(suggest_settings(f, index=i).roots[i], 6) for i in range(3)] == [1.0, 2.0, 3.0]
    assert suggest_settings(f, index=3).index == 0  # wraps around


def test_widens_the_search_when_needed():
    tip = suggest_settings(parse_function("x - 500"), -10, 10)
    assert tip.roots == [pytest.approx(500)]
    assert "searched" in tip.message


def test_repeated_root_is_reported_without_bisection():
    tip = suggest_settings(parse_function("(x-1)**2"))
    assert not tip.bisection_ok
    assert newton(parse_function("(x-1)**2"), tip.x0).converged


def test_no_real_root():
    tip = suggest_settings(parse_function("x**2 + 1"))
    assert tip.x0 is None
    assert tip.message.startswith("No root found")
