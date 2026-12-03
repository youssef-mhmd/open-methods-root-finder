"""The animation package: framing logic (no Manim needed), the command line, and one real render."""

from pathlib import Path

import pytest

from methods_root_finder.animation import cli as make_video
from methods_root_finder.animation.problem import MIN_SPAN, Problem, fit_view, fit_x, nice_step, solve
from methods_root_finder.animation.render import render


@pytest.mark.parametrize("span, step", [(10, 2), (4, 1), (0.4, 0.1), (60, 10), (1500, 250)])
def test_nice_step_gives_round_ticks(span, step):
    assert nice_step(span) == pytest.approx(step)


@pytest.mark.parametrize("method, name", [("newton", "Newton-Raphson"), ("secant", "Secant"),
                                          ("modsecant", "Modified Secant"), ("bisection", "Bisection")])
def test_solve_runs_the_apps_solvers(method, name):
    result = solve(Problem("x^3 - 2x - 5", x0=3.0, x_prev=1.0), method)
    assert result.method == name
    assert result.root == pytest.approx(2.0945514815, abs=1e-5)


def test_unknown_method_is_rejected():
    with pytest.raises(ValueError):
        solve(Problem(), "regula-falsi")


def test_view_contains_starts_root_and_steps():
    problem = Problem("x^3 - 2x - 5", x0=3.5, x_prev=1.0)
    (x_lo, x_hi, _), (y_lo, y_hi, _) = fit_view(problem, "secant", solve(problem, "secant"))
    assert x_lo <= 1.0 and x_hi >= 3.5
    assert y_lo <= 0 <= y_hi


def test_runaway_iterates_do_not_stretch_the_view():
    problem = Problem("atan(x)", x0=1.5)
    result = solve(problem, "newton")  # diverges to about 1e100
    x_lo, x_hi, _ = fit_x(result, [1.5])
    assert -10 < x_lo and x_hi < 10


def test_start_next_to_the_root_still_shows_the_curve():
    problem = Problem("x^2 - 2", x0=1.4142)
    x_lo, x_hi, _ = fit_x(solve(problem, "newton"), [1.4142])
    assert x_hi - x_lo >= MIN_SPAN


def test_pole_does_not_flatten_the_y_range():
    problem = Problem("1/(x - 1)", x0=3.0)
    _, (y_lo, y_hi, _) = fit_view(problem, "newton", solve(problem, "newton"))
    assert y_hi - y_lo < 1000


# ----- make_video.py command line --------------------------------------------------------


def test_missing_guesses_come_from_the_sign_change_scan(capsys):
    args = make_video.parse_args(["x^2 - 2", "-m", "secant", "--scan", "0", "5"])
    func = Problem("x^2 - 2").parsed()
    x0, x1 = make_video.pick_guesses(args, func, ["secant"])
    assert x1 < 2 ** 0.5 < x0
    assert "first sign change" in capsys.readouterr().out


def test_given_x0_is_kept_when_x1_is_not_needed():
    args = make_video.parse_args(["cos x = x", "--x0", "1"])
    assert make_video.pick_guesses(args, None, ["newton"]) == (1.0, 0.0)


def test_bad_function_exits_with_the_hint(capsys):
    with pytest.raises(SystemExit) as info:
        make_video.main(["(x + 1"])
    assert "Missing a closing ')'" in str(info.value)


def test_render_one_video(tmp_path):
    pytest.importorskip("manim")
    path = render("newton", Problem("x^2 - 2", x0=1.0), "low", 20.0, str(tmp_path))
    assert Path(path).stat().st_size > 10_000


def test_user_derivative_is_used():
    problem = Problem("x^2 - 2", x0=1.0, derivative="2*x + 1")  # a deliberately different f'
    assert solve(problem, "newton").iterations[0].dfx == 3.0


@pytest.mark.parametrize("typed, shown", [("x^2 - 2", "x^2 - 2"), ("cos x = x", "cos x − (x)"),
                                          ("f(x) = e^x - 3", "e^x - 3"), ("y = x² − 4", "x² − 4")])
def test_titles_show_f_of_x_not_the_equation(typed, shown):
    assert Problem(typed).display == shown
