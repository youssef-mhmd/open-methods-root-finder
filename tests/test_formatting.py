from methods_root_finder.core.bisection import bisection
from methods_root_finder.core.modified_secant import modified_secant
from methods_root_finder.core.parser import parse_function
from methods_root_finder.gui.plot_panel import step_lines
from methods_root_finder.utils.formatting import BISECTION_COLUMNS, MODIFIED_SECANT_COLUMNS, table_rows

CUBIC = parse_function("x**3 - 2*x - 5")


def test_bisection_rows_use_interval_columns():
    columns, rows = table_rows(bisection(CUBIC, 2.0, 3.0), decimals=2)
    assert columns == BISECTION_COLUMNS == ("i", "a", "b", "f(a)", "f(b)", "x_r", "Error (%)")
    assert rows[0] == ("0", "2.00", "3.00", "-1.00", "16.00", "2.50", "—")


def test_modified_secant_rows_show_slope_estimate():
    columns, rows = table_rows(modified_secant(CUBIC, 2.0), decimals=2)
    assert columns == MODIFIED_SECANT_COLUMNS == ("i", "x(i)", "f(x(i))", "f'(x(i)) ≈", "x(i+1)", "Error (%)")
    assert rows[0][:3] == ("0", "2.00", "-1.00")


def test_bisection_step_points_are_midpoints_on_the_axis():
    result = bisection(CUBIC, 2.0, 3.0)
    assert step_lines(result)[0] == ((2.5, 0.0),)
