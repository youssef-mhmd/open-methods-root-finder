"""Least-squares curve fitting, against known answers."""

import math

import pytest

from methods_root_finder.core.curve_fitting import (
    exponential_fit,
    linear_fit,
    model_value,
    polynomial_fit,
    power_fit,
)


def test_linear_fit_matches_the_textbook():
    # Chapra Example 17.1/17.2: a0 = 0.07142857, a1 = 0.8392857, r^2 = 0.868, sy/x = 0.7734
    xs = [1.0, 2, 3, 4, 5, 6, 7]
    ys = [0.5, 2.5, 2.0, 4.0, 3.5, 6.0, 5.5]
    fit = linear_fit(xs, ys)
    assert fit.coefficients["a0"] == pytest.approx(0.07142857, abs=1e-7)
    assert fit.coefficients["a1"] == pytest.approx(0.8392857, abs=1e-7)
    assert (fit.line.sum_x, fit.line.sum_y, fit.line.sum_x2, fit.line.sum_xy) == (28, 24, 140, 119.5)
    assert fit.r2 == pytest.approx(0.868, abs=1e-3)
    assert fit.std_error == pytest.approx(0.7734, abs=1e-4)
    assert fit.equation == "y = 0.0714286 + 0.839286 x"


def test_polynomial_fit_matches_the_textbook():
    # Chapra Example 17.5: y = 2.47857 + 2.35929 x + 1.86071 x^2, r^2 = 0.99851
    xs = [0.0, 1, 2, 3, 4, 5]
    ys = [2.1, 7.7, 13.6, 27.2, 40.9, 61.1]
    fit = polynomial_fit(xs, ys, 2)
    assert [fit.coefficients[k] for k in ("a0", "a1", "a2")] == pytest.approx([2.47857, 2.35929, 1.86071], abs=1e-5)
    assert fit.r2 == pytest.approx(0.99851, abs=1e-5)
    assert fit.normal_matrix[0] == pytest.approx([6, 15, 55, 152.6])  # n, Σx, Σx², Σy


def test_polynomial_of_degree_one_is_the_straight_line():
    xs, ys = [1.0, 2, 3, 4], [2.0, 3.9, 6.1, 8.0]
    assert polynomial_fit(xs, ys, 1).coefficients["a1"] == pytest.approx(linear_fit(xs, ys).coefficients["a1"])


def test_exponential_fit_recovers_an_exact_curve():
    xs = [0.0, 0.5, 1, 1.5, 2, 3]
    fit = exponential_fit(xs, [2 * math.exp(0.5 * x) for x in xs])
    assert fit.coefficients["a"] == pytest.approx(2) and fit.coefficients["b"] == pytest.approx(0.5)
    assert fit.r2 == pytest.approx(1)
    assert fit.big_y[0] == pytest.approx(math.log(2))


def test_power_fit_matches_the_textbook():
    # Chapra Example 17.4: log y = -0.300 + 1.75 log x, so y = 0.5 x^1.75
    xs = [1.0, 2, 3, 4, 5]
    ys = [0.5, 1.7, 3.4, 5.7, 8.4]
    fit = power_fit(xs, ys)
    assert fit.coefficients["a"] == pytest.approx(0.5, abs=0.01)
    assert fit.coefficients["b"] == pytest.approx(1.75, abs=0.01)
    assert model_value(fit, 2.0) == pytest.approx(fit.predicted[1])
    assert model_value(fit, -1.0) is None


@pytest.mark.parametrize(("fit", "xs", "ys", "message"), [
    (exponential_fit, [1.0, 2], [1.0, -1], "y to be positive"),
    (power_fit, [0.0, 2], [1.0, 2], "x and y to be positive"),
    (linear_fit, [1.0, 1], [1.0, 2], "must not all be the same"),
    (linear_fit, [1.0], [1.0], "at least 2 points"),
])
def test_bad_data_is_explained(fit, xs, ys, message):
    with pytest.raises(ValueError, match=message):
        fit(xs, ys)


def test_polynomial_needs_enough_points():
    with pytest.raises(ValueError, match="at least 3"):
        polynomial_fit([1.0, 2.0], [1.0, 2.0], 2)
