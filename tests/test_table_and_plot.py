"""Iteration tables and plot helpers: the pure code behind the web page."""

from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import parse_function
from methods_root_finder.core.secant import secant
from methods_root_finder.utils.plotting import plot_window, step_lines
from methods_root_finder.utils.formatting import NEWTON_COLUMNS, SECANT_COLUMNS, table_rows

CUBIC = parse_function("x**3 - 2*x - 5")


def test_newton_rows_follow_prd_columns():
    result = newton(CUBIC, 2.0)
    columns, rows = table_rows(result, decimals=3)
    assert columns == NEWTON_COLUMNS == ("i", "x(i)", "f(x(i))", "f'(x(i))", "x(i+1)", "Error (%)")
    assert rows[0] == ("0", "2.000", "-1.000", "10.000", "2.100", "4.762")
    assert len(rows) == len(result.iterations)


def test_secant_rows_follow_prd_columns():
    result = secant(parse_function("x**2 - 4"), 1.0, 3.0)
    columns, rows = table_rows(result, decimals=2)
    assert columns == SECANT_COLUMNS == ("i", "x(i-1)", "x(i)", "f(x(i-1))", "f(x(i))", "x(i+1)", "Error (%)")
    assert rows[0][:6] == ("0", "1.00", "3.00", "-3.00", "5.00", "1.75")


def test_undefined_error_is_shown_as_dash():
    result = newton(parse_function("x"), 1.0)  # x_next = 0, so error is undefined
    _, rows = table_rows(result, decimals=6)
    assert rows[0][-1] == "—"


def test_huge_values_use_scientific_notation():
    result = newton(parse_function("atan(x)"), 1.5)
    _, rows = table_rows(result, decimals=4)
    assert "e+" in rows[-1][4]


def test_plot_window_contains_all_iterates_and_root():
    result = newton(CUBIC, 2.0)
    lo, hi = plot_window([result], starts=[2.0])
    assert lo < 2.0 < hi and lo < result.root < hi
    assert hi - lo >= 1.0


def test_plot_window_ignores_runaway_iterates():
    result = newton(parse_function("atan(x)"), 1.5)
    lo, hi = plot_window([result], starts=[1.5])
    assert hi - lo < 1e4


def test_newton_step_lines_are_tangents_to_x_axis():
    result = newton(CUBIC, 2.0)
    (x_a, y_a), (x_b, y_b) = step_lines(result)[0]
    first = result.iterations[0]
    assert (x_a, y_a) == (first.x, first.fx)
    assert (x_b, y_b) == (first.x_next, 0.0)


def test_secant_step_lines_pass_through_both_points():
    result = secant(parse_function("x**2 - 4"), 1.0, 3.0)
    pts = step_lines(result)[0]
    first = result.iterations[0]
    assert pts[0] == (first.x_prev, first.fx_prev)
    assert pts[1] == (first.x, first.fx)
    assert pts[2] == (first.x_next, 0.0)


def test_step_lines_skip_iterations_starting_outside_the_view():
    result = newton(parse_function("atan(x)"), 1.5)
    lo, hi = plot_window([result], starts=[1.5])
    lines = step_lines(result, x_range=(lo, hi))
    assert lines and all(lo <= pts[-2][0] <= hi for pts in lines)
    assert len(lines) < len(result.iterations)


def test_step_lines_are_capped_for_long_runs():
    result = newton(parse_function("x**3 - 2*x + 2"), 0.0)  # cycles for 50 iterations
    assert len(step_lines(result)) == 20
