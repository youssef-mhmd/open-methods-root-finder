"""Newton's divided differences and Lagrange, against known answers."""

import math

import pytest

from methods_root_finder.core.interpolation import (
    divided_difference_table,
    lagrange_interpolate,
    newton_interpolate,
)

# Estimate ln 2 from ln 1, ln 4 and ln 6 (Chapra, Numerical Methods for Engineers, Example 18.2/18.4)
XS = [1.0, 4.0, 6.0]
YS = [0.0, 1.386294, 1.791759]


def test_divided_difference_table():
    table = divided_difference_table(XS, YS)
    assert table[0][0] == 0.0
    assert table[0][1] == pytest.approx(0.4620981, abs=1e-6)  # f[x0, x1]
    assert table[1][1] == pytest.approx(0.2027326, abs=1e-6)  # f[x1, x2]
    assert table[0][2] == pytest.approx(-0.05187311, abs=1e-6)  # f[x0, x1, x2]
    assert [len(row) for row in table] == [3, 2, 1]


def test_newton_estimate_of_ln2():
    result = newton_interpolate(XS, YS, 2.0)
    assert result.value == pytest.approx(0.5658444, abs=1e-6)
    assert sum(result.terms) == pytest.approx(result.value)
    assert result.coefficients == [result.table[0][0], result.table[0][1], result.table[0][2]]


def test_lagrange_gives_the_same_polynomial():
    result = lagrange_interpolate(XS, YS, 2.0)
    assert result.value == pytest.approx(0.5658444, abs=1e-6)
    assert sum(result.basis) == pytest.approx(1.0)  # the basis polynomials always add up to 1


def test_cubic_is_reproduced_exactly():
    f = lambda x: x**3 - 2 * x + 1  # noqa: E731
    xs = [-1.0, 0.5, 2.0, 3.0]
    ys = [f(x) for x in xs]
    for x in (-2.0, 0.0, 1.3, 4.0):
        assert newton_interpolate(xs, ys, x).value == pytest.approx(f(x))
        assert lagrange_interpolate(xs, ys, x).value == pytest.approx(f(x))


def test_passes_through_every_point():
    xs, ys = [0.0, 1.0, 3.0, 4.5], [2.0, -1.0, 5.0, 0.5]
    for x, y in zip(xs, ys):
        assert newton_interpolate(xs, ys, x).value == pytest.approx(y)
        assert lagrange_interpolate(xs, ys, x).value == pytest.approx(y)


def test_more_points_get_closer_to_ln2():
    xs = [1.0, 4.0, 6.0, 5.0]
    ys = [math.log(x) for x in xs]
    assert newton_interpolate(xs, ys, 2.0).value == pytest.approx(0.6287686, abs=1e-6)  # Chapra Ex. 18.3


@pytest.mark.parametrize(("xs", "ys", "message"), [
    ([1.0, 2.0], [1.0], "same number"),
    ([1.0], [1.0], "at least two"),
    ([1.0, 1.0], [2.0, 3.0], "must all be different"),
])
def test_bad_points_are_explained(xs, ys, message):
    with pytest.raises(ValueError, match=message):
        newton_interpolate(xs, ys, 0.0)
    with pytest.raises(ValueError, match=message):
        lagrange_interpolate(xs, ys, 0.0)
