import math

import pytest

from methods_root_finder.core.parser import (
    PARSE_ERROR_MESSAGE,
    ParseError,
    UndefinedError,
    parse_function,
)


def test_parses_polynomial_and_evaluates():
    fn = parse_function("x**3 - 2*x - 5")
    assert fn.f(2.0) == pytest.approx(-1.0)


def test_caret_is_power():
    fn = parse_function("x^2 - 4")
    assert fn.f(3.0) == pytest.approx(5.0)


def test_derivative_is_computed_automatically():
    fn = parse_function("x**3 - 2*x - 5")
    assert fn.df(2.0) == pytest.approx(10.0)  # 3x^2 - 2
    assert fn.derivative_text == "3*x**2 - 2"


def test_user_derivative_overrides_automatic_one():
    fn = parse_function("x**2", derivative="5")
    assert fn.df(1.0) == pytest.approx(5.0)


def test_common_functions_and_constants():
    fn = parse_function("exp(-x) - x + cos(x) + ln(e) + sqrt(4) + abs(-1) + pi")
    expected = math.exp(-1) - 1 + math.cos(1) + 1 + 2 + 1 + math.pi
    assert fn.f(1.0) == pytest.approx(expected)


@pytest.mark.parametrize(
    "text",
    ["abc + ", "", "   ", "abc", "y + 1", "x +* 2", "__import__('os')", "x.real", "sin"],
)
def test_invalid_text_raises_parse_error(text):
    with pytest.raises(ParseError) as info:
        parse_function(text)
    assert str(info.value) == PARSE_ERROR_MESSAGE


def test_invalid_derivative_text_raises_parse_error():
    with pytest.raises(ParseError):
        parse_function("x**2", derivative="abc + ")


@pytest.mark.parametrize("text, x", [("log(x)", -1.0), ("sqrt(x)", -4.0), ("1/x", 0.0), ("x**0.5", -1.0)])
def test_value_outside_domain_raises_undefined(text, x):
    fn = parse_function(text)
    with pytest.raises(UndefinedError) as info:
        fn.f(x)
    assert info.value.x == x


def test_vectorized_evaluation_for_plotting():
    fn = parse_function("x**2")
    import numpy as np

    ys = fn.f_vec(np.array([1.0, 2.0, 3.0]))
    assert list(ys) == [1.0, 4.0, 9.0]


def test_vectorized_constant_has_input_shape():
    import numpy as np

    fn = parse_function("5")
    assert fn.f_vec(np.zeros(4)).shape == (4,)


@pytest.mark.parametrize(
    "friendly, plain",
    [
        ("3x^2 - 2x + 1", "3*x**2 - 2*x + 1"),
        ("x² - 4", "x**2 - 4"),
        ("x³−2x−5", "x**3 - 2*x - 5"),
        ("√x - 2", "sqrt(x) - 2"),
        ("√(x+1)", "sqrt(x+1)"),
        ("|x - 1| - 2", "abs(x - 1) - 2"),
        ("||x| - 1|", "abs(abs(x) - 1)"),
        ("2×x ÷ 4", "2*x/4"),
        ("πx - 1", "pi*x - 1"),
        ("sinx", "sin(x)"),
        ("2xcosx", "2*x*cos(x)"),
        ("xe^-x", "x*exp(-x)"),
        ("sin²x", "sin(x)**2"),
        ("cos(x) = x", "cos(x) - x"),
        ("x^2 = 4", "x**2 - 4"),
        ("f(x) = x^3 - 2x - 5", "x**3 - 2*x - 5"),
        ("y = e^x - 3", "exp(x) - 3"),
        ("1.5e2 - x", "150 - x"),
    ],
)
def test_friendly_notation_is_understood(friendly, plain):
    fn, expected = parse_function(friendly), parse_function(plain)
    for x in (0.3, 0.7, 1.9):
        assert fn.f(x) == pytest.approx(expected.f(x))


@pytest.mark.parametrize(
    "text, hint",
    [
        ("(x + 1", "Missing a closing ')'."),
        ("x + 1)", "Too many ')'."),
        ("y + 1", "Unknown name 'y'. Use x as the variable."),
        ("x$2", "Unknown symbol: $"),
        ("x +", "The function ends with an operator."),
        ("sin", "A function name needs an argument, e.g. sin(x)."),
        ("x = 1 = 2", "Use at most one '=' sign."),
    ],
)
def test_parse_error_gives_a_hint(text, hint):
    with pytest.raises(ParseError) as info:
        parse_function(text)
    assert str(info.value) == PARSE_ERROR_MESSAGE
    assert info.value.hint == hint
