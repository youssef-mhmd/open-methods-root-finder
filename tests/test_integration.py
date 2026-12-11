"""Trapezoidal and Simpson's 1/3 rule, against known answers."""

import math

import pytest

from methods_root_finder.core.integration import simpson, trapezoidal


def f(x):  # Chapra's example polynomial, exact integral from 0 to 0.8 = 1.640533
    return 0.2 + 25 * x - 200 * x**2 + 675 * x**3 - 900 * x**4 + 400 * x**5


@pytest.mark.parametrize(("n", "expected"), [(1, 0.1728), (2, 1.0688), (4, 1.4848)])
def test_trapezoidal_known_values(n, expected):
    assert trapezoidal(f, 0, 0.8, n).value == pytest.approx(expected, abs=1e-4)


@pytest.mark.parametrize(("n", "expected"), [(2, 1.367467), (4, 1.623467)])
def test_simpson_known_values(n, expected):
    assert simpson(f, 0, 0.8, n).value == pytest.approx(expected, abs=1e-6)


def test_weights_follow_the_formulas():
    assert trapezoidal(f, 0, 1, 4).weights == [1, 2, 2, 2, 1]
    assert simpson(f, 0, 1, 6).weights == [1, 4, 2, 4, 2, 4, 1]


def test_simpson_is_exact_for_cubics():
    cubic = lambda x: x**3 - 2 * x  # noqa: E731
    assert simpson(cubic, 0, 2, 2).value == pytest.approx(0.0, abs=1e-12)  # 2^4/4 - 2^2 = 0


def test_both_converge_to_the_exact_value():
    exact = 2.0  # integral of sin from 0 to pi
    errors_t = [abs(trapezoidal(math.sin, 0, math.pi, n).value - exact) for n in (4, 8, 16)]
    errors_s = [abs(simpson(math.sin, 0, math.pi, n).value - exact) for n in (4, 8, 16)]
    assert errors_t[0] > errors_t[1] > errors_t[2]
    assert errors_t[1] / errors_t[2] == pytest.approx(4, rel=0.02)  # error ~ h^2
    assert errors_s[1] / errors_s[2] == pytest.approx(16, rel=0.03)  # error ~ h^4


def test_reversed_limits_change_the_sign():
    assert trapezoidal(math.sin, math.pi, 0, 8).value == pytest.approx(-trapezoidal(math.sin, 0, math.pi, 8).value)


@pytest.mark.parametrize("n", [0, 3])
def test_simpson_needs_an_even_n(n):
    with pytest.raises(ValueError, match="even number"):
        simpson(f, 0, 1, n)


def test_undefined_points_are_reported():
    with pytest.raises(ValueError, match="undefined at x = 0"):
        trapezoidal(lambda x: 1 / x if x else math.inf, 0, 1, 4)
