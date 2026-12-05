from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import parse_function
from methods_root_finder.core.secant import secant
from methods_root_finder.gui.compare_panel import COMPARE_COLUMNS, comparison_rows, error_series

CUBIC = parse_function("x**3 - 2*x - 5")


def test_comparison_has_one_row_per_method():
    results = [newton(CUBIC, 2.0), secant(CUBIC, 2.0, 3.0)]
    rows = comparison_rows(results, decimals=4)
    assert COMPARE_COLUMNS == ("Method", "Status", "Iterations", "Root", "Final error (%)", "Order p", "f evaluations", "Time (ms)")
    assert [r[0] for r in rows] == ["Newton-Raphson", "Secant"]
    newton_row = rows[0]
    assert newton_row[1] == "Converged"
    assert newton_row[2] == str(len(results[0].iterations))
    assert newton_row[3] == "2.0946"
    assert 1.7 < float(newton_row[5]) < 2.3
    assert newton_row[6] == str(2 * len(results[0].iterations))
    assert newton_row[7] == f"{results[0].elapsed_ms:.3f}"


def test_failed_method_shows_failed_and_dash_root():
    rows = comparison_rows([newton(parse_function("x**2 - 4"), 0.0)], decimals=4)
    assert rows[0][1] == "Failed"
    assert rows[0][3] == "—"


def test_error_series_numbers_iterations_from_one():
    result = newton(CUBIC, 2.0)
    iters, errors = error_series(result)
    assert iters[0] == 1
    assert errors[0] == result.iterations[0].error


def test_error_series_skips_undefined_and_zero_errors():
    # Root at 0: the last step has x(i+1) = 0, so its error is undefined (None).
    result = newton(parse_function("x"), 1.0)
    assert error_series(result) == ([], [])
