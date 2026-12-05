import pytest

from methods_root_finder.core.analysis import convergence_order, find_sign_changes, truncate
from methods_root_finder.core.bisection import bisection
from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import parse_function
from methods_root_finder.core.secant import secant

CUBIC = parse_function("x**3 - 2*x - 5")


# ----- convergence order (PRD bonus 3) -----------------------------------------------


def test_newton_order_is_about_two():
    assert convergence_order(newton(CUBIC, 3.0)) == pytest.approx(2.0, abs=0.3)


def test_secant_order_is_about_golden_ratio():
    assert convergence_order(secant(CUBIC, 4.0, 3.0)) == pytest.approx(1.618, abs=0.3)


def test_bisection_order_is_one():
    assert convergence_order(bisection(CUBIC, 2.0, 3.0)) == pytest.approx(1.0, abs=0.05)


def test_order_needs_three_steps():
    assert convergence_order(newton(parse_function("x - 1"), 0.0)) is None


# ----- auto-guess helper (PRD bonus 7) -----------------------------------------------


def test_finds_single_sign_change():
    brackets = find_sign_changes(CUBIC, -10, 10)
    assert len(brackets) == 1
    lo, hi = brackets[0]
    assert lo < 2.0945515 < hi


def test_finds_every_sign_change():
    brackets = find_sign_changes(parse_function("x**2 - 4"), -10, 10)
    assert [round((lo + hi) / 2) for lo, hi in brackets] == [-2, 2]


def test_ignores_poles():
    assert find_sign_changes(parse_function("tan(x)"), 1.0, 2.0) == []


def test_skips_points_where_f_is_undefined():
    brackets = find_sign_changes(parse_function("log(x)"), -1.0, 3.0)
    assert len(brackets) == 1 and brackets[0][0] <= 1.0 < brackets[0][1]


def test_exact_zero_on_grid_is_found():
    brackets = find_sign_changes(parse_function("x"), -1.0, 1.0, samples=2)
    assert any(lo <= 0.0 <= hi for lo, hi in brackets)


# ----- step-by-step mode (PRD bonus 1) -----------------------------------------------


def test_truncate_hides_later_iterations_and_outcome():
    full = newton(CUBIC, 3.0)
    partial = truncate(full, 2)
    assert partial.iterations == full.iterations[:2]
    assert partial.root is None and not partial.converged
    assert partial.message == f"Step 2 of {len(full.iterations)}"


def test_truncate_at_the_end_returns_full_result():
    full = newton(CUBIC, 3.0)
    assert truncate(full, len(full.iterations)) is full


# ----- written comparison (project brief: accuracy, iterations, efficiency, convergence) ----


def test_discussion_covers_the_four_criteria():
    from methods_root_finder.core.analysis import discuss

    sections = discuss([newton(CUBIC, 2.0), secant(CUBIC, 2.0, 3.0)])
    assert [h for h, _ in sections] == ["Accuracy", "Iterations", "Efficiency", "Convergence"]
    text = " ".join(body for _, body in sections)
    assert "Newton-Raphson" in text and "Secant" in text
    assert "agree to about" in text


def test_evaluations_count_derivative_for_newton():
    from methods_root_finder.core.analysis import evaluations

    n, s = newton(CUBIC, 2.0), secant(CUBIC, 2.0, 3.0)
    assert evaluations(n) == 2 * len(n.iterations)
    assert evaluations(s) == len(s.iterations)


def test_discussion_reports_failures():
    from methods_root_finder.core.analysis import discuss

    sections = dict(discuss([newton(parse_function("x**2 - 4"), 0.0), secant(CUBIC, 2.0, 3.0)]))
    assert "did not give a root" in sections["Accuracy"]
    assert "Bisection always converges" in sections["Convergence"]


def test_discussion_empty_without_results():
    from methods_root_finder.core.analysis import discuss

    assert discuss([]) == []
