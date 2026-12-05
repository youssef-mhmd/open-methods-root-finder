"""Smoke tests that drive the real Tk window (skipped when no display is available)."""

import tkinter as tk

import pytest

from methods_root_finder.gui.app import App


@pytest.fixture
def app():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display")
    root.withdraw()
    application = App(root)
    yield application
    root.destroy()


def fill(app, function, x0, x_prev="", method="newton"):
    panel = app.input_panel
    panel.function_var.set(function)
    panel.x0_var.set(x0)
    panel.x_prev_var.set(x_prev)
    panel.method_var.set(method)
    app.root.update()


def test_newton_solve_fills_table_summary_and_plot(app):
    fill(app, "x**3 - 2*x - 5", "2")
    app.solve()
    tree = app.table_panel.trees["Newton-Raphson"]
    rows = tree.get_children()
    assert len(rows) == len(app.last_results[0].iterations)
    assert "final" in tree.item(rows[-1], "tags")
    assert "2.094551" in app.summary_var.get()
    assert app.plot_panel.axes.lines  # f(x) and the tangent lines were drawn


def test_secant_needs_and_uses_x_prev(app):
    fill(app, "x**3 - 2*x - 5", "3", x_prev="2", method="secant")
    app.solve()
    assert "Secant" in app.table_panel.trees
    assert app.last_results[0].converged


def test_both_runs_two_methods(app):
    fill(app, "exp(-x) - x", "1", x_prev="0", method="both")
    app.solve()
    assert set(app.table_panel.trees) == {"Newton-Raphson", "Secant"}


def test_both_fills_comparison_tab(app):
    fill(app, "x**3 - 2*x - 5", "3", x_prev="2", method="both")
    app.solve()
    tree = app.compare_panel.tree
    assert len(tree.get_children()) == 2
    assert len(app.compare_panel.axes.lines) == 2  # one error curve per method
    assert app.compare_panel.axes.get_yscale() == "log"


def test_export_csv_and_plot_from_app(app, tmp_path):
    fill(app, "x**3 - 2*x - 5", "2")
    app.solve()
    csv_path, png_path = tmp_path / "t.csv", tmp_path / "p.png"
    app.export_csv(csv_path)
    app.save_plot(png_path)
    assert csv_path.read_text(encoding="utf-8").startswith("Method,i,")
    assert png_path.read_bytes()[:4] == b"\x89PNG"
    assert str(png_path) in app.export_status_var.get()


def test_export_without_results_explains_why(app, tmp_path):
    path = tmp_path / "t.csv"
    app.export_csv(path)
    assert not path.exists()
    assert app.export_status_var.get() == "Nothing to export yet. Press Solve first."


def test_export_failure_is_reported_not_raised(app, tmp_path):
    fill(app, "x - 1", "0")
    app.solve()
    app.export_csv(tmp_path / "missing-folder" / "t.csv")
    assert app.export_status_var.get().startswith("Could not save")


# ----- M6 bonus features --------------------------------------------------------------


def test_modified_secant_uses_delta(app):
    fill(app, "x**3 - 2*x - 5", "2", method="modsecant")
    app.input_panel.delta_var.set("0.001")
    app.solve()
    assert app.last_results[0].method == "Modified Secant"
    assert app.last_results[0].converged


def test_bisection_uses_x_prev_and_x0_as_interval(app):
    fill(app, "x**3 - 2*x - 5", "3", x_prev="2", method="bisection")
    app.solve()
    assert app.last_results[0].method == "Bisection"
    assert app.table_panel.trees["Bisection"].heading("#2", "text") == "a"


def test_compare_all_runs_four_methods(app):
    fill(app, "x**3 - 2*x - 5", "3", x_prev="2", method="all")
    app.solve()
    assert [r.method for r in app.last_results] == ["Newton-Raphson", "Secant", "Modified Secant", "Bisection"]
    assert len(app.compare_panel.tree.get_children()) == 4


def test_discussion_tab_explains_the_comparison(app):
    discussion = app.compare_panel.discussion
    assert app.bottom_tabs.tab(discussion, "text") == "Discussion"
    fill(app, "x**3 - 2*x - 5", "3", x_prev="2", method="both")
    app.solve()
    text = discussion.text_var.get()
    for heading in ("Accuracy:", "Iterations:", "Efficiency:", "Convergence:"):
        assert heading in text
    app.clear()
    assert discussion.text_var.get() == discussion.EMPTY


def test_summary_shows_convergence_order(app):
    fill(app, "x**3 - 2*x - 5", "3")
    app.solve()
    assert "order p ≈ " in app.summary_var.get()


def test_step_mode_reveals_one_iteration_at_a_time(app):
    fill(app, "x**3 - 2*x - 5", "3")
    app.next_step()
    tree = app.table_panel.trees["Newton-Raphson"]
    assert len(tree.get_children()) == 1
    assert "Step 1 of" in app.summary_var.get()
    app.next_step()
    assert len(app.table_panel.trees["Newton-Raphson"].get_children()) == 2
    for _ in range(20):
        app.next_step()
    assert app.last_results[0].converged
    assert "converged" in app.summary_var.get()


def test_step_mode_restarts_when_inputs_change(app):
    fill(app, "x**3 - 2*x - 5", "3")
    app.next_step()
    app.next_step()
    fill(app, "x**3 - 2*x - 5", "2")
    app.next_step()
    assert len(app.table_panel.trees["Newton-Raphson"].get_children()) == 1


def test_play_steps_until_done_then_stops(app):
    fill(app, "x**3 - 2*x - 5", "3")
    app.toggle_play()
    assert app.playing
    for _ in range(30):
        app._play_tick()
    assert not app.playing
    assert app.last_results[0].converged


def test_example_dropdown_loads_selected_example(app):
    from methods_root_finder.core.examples import EXAMPLES

    app.input_panel.select_example(EXAMPLES[2].label)
    assert app.input_panel.function_var.get() == EXAMPLES[2].function


def test_every_example_solves_from_the_gui(app):
    """Loading an example sets every input; solving then matches the expected outcome per method."""
    from methods_root_finder.core.examples import EXAMPLES

    for ex in EXAMPLES:
        app.input_panel.method_var.set("newton")
        app.input_panel.tol_var.set("5")  # loading must reset this
        app.input_panel.select_example(ex.label)
        app.solve()
        assert app.input_panel.method_var.get() == "all"
        by_method = {r.method: r for r in app.last_results}
        assert len(by_method) == 4, ex.label
        assert all(r.converged for r in app.last_results), ex.label


def test_suggest_fills_starting_values_from_sign_change(app):
    panel = app.input_panel
    fill(app, "x**3 - 2*x - 5", "")
    panel.scan_from_var.set("-10")
    panel.scan_to_var.set("10")
    panel.suggest_guesses()
    lo, hi = sorted((float(panel.x_prev_var.get()), float(panel.x0_var.get())))
    assert lo < 2.0945515 < hi
    assert "every method converges" in panel.suggest_var.get()


def test_suggest_reports_when_nothing_found(app):
    fill(app, "x**2 + 1", "")
    app.input_panel.suggest_guesses()
    assert app.input_panel.suggest_var.get().startswith("No root found")


def test_suggested_settings_make_every_method_converge(app):
    panel = app.input_panel
    fill(app, "x*exp(x) - 2", "", method="all")
    panel.suggest_guesses()
    app.solve()
    assert all(r.converged for r in app.last_results)


def test_typing_a_new_function_suggests_settings(app):
    panel = app.input_panel
    panel.function_var.set("x**5 - x - 1")
    panel.refresh_preview()  # what the typing delay ends with
    assert panel.x0_var.get() and panel.x_prev_var.get()
    assert panel.suggest_var.get().startswith("Suggested:")
    # A further edit replaces the app's own values...
    first = panel.x0_var.get()
    panel.function_var.set("exp(x) - 1000")
    panel.refresh_preview()
    assert panel.x0_var.get() != first


def test_typing_never_overwrites_values_the_user_typed(app):
    panel = app.input_panel
    fill(app, "x**3 - 2*x - 5", "7", x_prev="8")
    panel.refresh_preview()
    assert (panel.x0_var.get(), panel.x_prev_var.get()) == ("7", "8")


def test_editing_an_example_function_suggests_new_settings(app):
    panel = app.input_panel
    panel.select_example("Cubic (normal case)")
    panel.refresh_preview()
    assert panel.x0_var.get() == "2"  # the example's own settings stay
    panel.function_var.set("x**3 - 2*x - 50")
    panel.refresh_preview()
    lo, hi = sorted((float(panel.x_prev_var.get()), float(panel.x0_var.get())))
    assert lo < 3.9 < hi  # the new root (about 3.9) is inside


def test_suggest_again_moves_to_the_next_root(app):
    panel = app.input_panel
    fill(app, "x**2 - 4", "")
    panel.suggest_guesses()
    first = float(panel.x0_var.get())
    panel.suggest_guesses()
    second = float(panel.x0_var.get())
    assert (first < 0) != (second < 0)  # one is near -2, the other near 2


def test_repeated_root_switches_away_from_bisection(app):
    panel = app.input_panel
    fill(app, "(x-1)**2", "", method="all")
    panel.suggest_guesses()
    assert panel.method_var.get() == "both"
    assert "Bisection cannot be used" in panel.suggest_var.get()


def test_dark_theme_toggle_recolors_plot(app):
    from methods_root_finder.gui import theme

    fill(app, "x - 1", "0")
    app.solve()
    app.dark_var.set(True)
    app.toggle_theme()
    assert theme.current() is theme.DARK
    assert app.plot_panel.figure.get_facecolor()[:3] != (1.0, 1.0, 1.0)
    app.dark_var.set(False)
    app.toggle_theme()
    assert theme.current() is theme.LIGHT


def test_keyboard_shortcuts_are_bound(app):
    for sequence in ("<Return>", "<Control-s>", "<Control-l>"):
        assert app.root.bind(sequence)


def test_report_pdf_from_app(app, tmp_path):
    fill(app, "x**3 - 2*x - 5", "3", x_prev="2", method="both")
    app.solve()
    path = tmp_path / "r.pdf"
    app.export_report(path)
    assert path.read_bytes()[:5] == b"%PDF-"


def test_bad_function_shows_prd_message_and_keeps_running(app):
    fill(app, "abc + ", "1")
    app.solve()
    assert app.summary_var.get() == "Could not read the function. Example: x**3 - 2*x - 5"
    assert not app.table_panel.trees


def test_bad_number_shows_message(app):
    fill(app, "x - 1", "two")
    app.solve()
    assert "x0" in app.summary_var.get()


def test_solver_failure_message_is_shown(app):
    fill(app, "x**2 - 4", "0")
    app.solve()
    assert "Derivative is zero at x = 0" in app.summary_var.get()


def test_derivative_preview_and_override(app):
    panel = app.input_panel
    panel.function_var.set("x**3")
    panel.refresh_preview()
    assert panel.derivative_var.get() == "3*x**2"
    panel.edit_derivative_var.set(True)
    panel.derivative_var.set("7")
    fill(app, "x**3", "1")
    app.solve()
    assert app.last_results[0].iterations[0].dfx == 7.0


def test_clear_resets_everything(app):
    fill(app, "x**3 - 2*x - 5", "2")
    app.solve()
    app.clear()
    assert not app.table_panel.trees
    assert app.summary_var.get() == ""
    assert app.input_panel.function_var.get() == ""


def test_load_example_cycles_through_examples(app):
    app.input_panel.load_example()
    first = app.input_panel.function_var.get()
    app.input_panel.load_example()
    assert app.input_panel.function_var.get() != first


def test_x_prev_hidden_for_newton(app):
    fill(app, "x", "1", method="secant")
    assert app.input_panel.x_prev_entry.winfo_manager() == "grid"
    fill(app, "x", "1", method="newton")
    assert app.input_panel.x_prev_entry.winfo_manager() == ""


def test_keypad_inserts_at_cursor_and_wraps_selection(app):
    panel = app.input_panel
    panel.function_var.set("x")
    panel.function_entry.icursor("end")
    panel.insert_into_function("^2")
    assert panel.function_var.get() == "x^2"
    panel.function_entry.selection_range(0, "end")
    panel.insert_into_function("sqrt(", ")")
    assert panel.function_var.get() == "sqrt(x^2)"
    panel.function_var.set("sin")
    panel.function_entry.icursor("end")
    panel.insert_into_function("(", ")")
    assert panel.function_entry.index("insert") == 4  # cursor between the brackets


def test_preview_shows_parse_hint(app):
    panel = app.input_panel
    panel.function_var.set("(x + 1")
    panel.refresh_preview()
    assert "Missing a closing ')'" in str(panel.preview.cget("text"))
    panel.function_var.set("x² = 4")
    panel.refresh_preview()
    assert panel.derivative_var.get() == "2*x"


# ----- Make Video ------------------------------------------------------------------------


def wait_for_video(app, thread, timeout=120):
    import time

    end = time.monotonic() + timeout
    while (thread.is_alive() or app.input_panel.video_button.instate(["disabled"])) and time.monotonic() < end:
        app.root.update()
        time.sleep(0.05)


def test_make_video_renders_the_current_inputs(app, tmp_path):
    pytest.importorskip("manim")
    fill(app, "cos x = x", "1")
    thread = app.make_video(out_dir=tmp_path, open_when_done=False)
    assert thread is not None
    assert app.input_panel.video_button.instate(["disabled"])  # no double renders
    wait_for_video(app, thread)
    assert [p.name for p in tmp_path.glob("*.mp4")] == ["newton.mp4"]
    assert "Saved 1 video" in app.input_panel.video_status_var.get()
    assert app.input_panel.video_button.instate(["!disabled"])


def test_make_video_uses_every_input(app, tmp_path, monkeypatch):
    calls = {}

    def fake_make_videos(videos, problem, folder, quality, on_result=None):
        calls.update(videos=videos, problem=problem, quality=quality)
        for v in videos:
            on_result(v, str(folder / f"{v}.mp4"), None)
        return {v: str(folder / f"{v}.mp4") for v in videos}

    monkeypatch.setattr("methods_root_finder.gui.app.make_videos", fake_make_videos)
    monkeypatch.setattr("methods_root_finder.gui.app.manim_available", lambda: True)
    fill(app, "x² − 2", "2", x_prev="1", method="both")
    app.input_panel.tol_var.set("0.01")
    app.input_panel.video_quality_var.set("High (1080p)")
    wait_for_video(app, app.make_video(out_dir=tmp_path, open_when_done=False))
    assert calls["videos"] == ["newton", "secant", "compare"]
    assert calls["quality"] == "high"
    problem = calls["problem"]
    assert (problem.function, problem.x0, problem.x_prev, problem.tol) == ("x² − 2", 2.0, 1.0, 0.01)
    assert "Saved 3 videos" in app.input_panel.video_status_var.get()


def test_make_video_reports_bad_input_without_rendering(app, tmp_path):
    fill(app, "(x + 1", "1")
    assert app.make_video(out_dir=tmp_path, open_when_done=False) is None
    assert not list(tmp_path.iterdir())
