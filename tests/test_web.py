"""The web app's JSON API, driven through FastAPI's test client (no browser or server needed)."""

import pytest
from fastapi.testclient import TestClient

from methods_root_finder.core._common import DEFAULT_MAX_ITER
from methods_root_finder.core.examples import EXAMPLES
from methods_root_finder.web import server

ROOT = 2.0945514815423265  # of x^3 - 2x - 5


@pytest.fixture
def client():
    return TestClient(server.app)


def form(**changes):
    body = {"function": "x**3 - 2*x - 5", "derivative": None, "method": "newton", "x0": "2", "x_prev": "3",
            "delta": "0.01", "tol": "0.0001", "max_iter": "50", "scan_from": "-10", "scan_to": "10"}
    body.update(changes)
    return body


def solve(client, **changes):
    res = client.post("/api/solve", json=form(**changes))
    assert res.status_code == 200, res.text
    return res.json()


def test_page_and_meta(client):
    assert "<div id=\"root\">" in client.get("/").text
    meta = client.get("/api/meta").json()
    assert set(meta["methods"]) == {"newton", "secant", "modsecant", "bisection", "both", "all"}
    assert len(meta["examples"]) == len(EXAMPLES)
    assert meta["defaults"]["tol"] == "0.0001" and meta["defaults"]["max_iter"] == str(DEFAULT_MAX_ITER)


def test_newton_solve_fills_table_summary_and_plot(client):
    data = solve(client)
    (result,) = data["results"]
    assert result["method"] == "Newton-Raphson" and result["converged"]
    assert result["root"] == pytest.approx(ROOT)
    assert result["columns"] == ["i", "x(i)", "f(x(i))", "f'(x(i))", "x(i+1)", "Error (%)"]
    assert len(result["rows"]) == len(result["next"])
    assert result["summary"]["status"] == "converged"
    assert any(label == "order p" for label, _ in result["summary"]["lines"])
    assert len(data["plot"]["curve"]["x"]) > 100 and data["plot"]["methods"][0]["lines"]
    assert data["discussion"] == []  # only for two or more methods


@pytest.mark.parametrize(("method", "names"), [
    ("secant", ["Secant"]),
    ("modsecant", ["Modified Secant"]),
    ("bisection", ["Bisection"]),
    ("both", ["Newton-Raphson", "Secant"]),
    ("all", ["Newton-Raphson", "Secant", "Modified Secant", "Bisection"]),
])
def test_every_method_option_runs_its_methods(client, method, names):
    data = solve(client, method=method)
    assert [r["method"] for r in data["results"]] == names
    assert all(r["converged"] and r["root"] == pytest.approx(ROOT, abs=1e-5) for r in data["results"])
    if len(names) > 1:
        assert [row[0] for row in data["comparison"]["rows"]] == names
        assert data["discussion"]


def test_every_example_converges_with_every_method(client):
    for ex in EXAMPLES:
        data = solve(client, function=ex.function, x0=str(ex.x0), x_prev=str(ex.x_prev), method=ex.method)
        assert all(r["converged"] for r in data["results"]), ex.label


def test_step_mode_shows_one_iteration_at_a_time(client):
    full = solve(client)
    total = full["steps"]["total"]
    first = client.post("/api/solve", json={**form(), "steps": 1}).json()
    assert first["steps"] == {"shown": 1, "total": total, "stepping": True}
    assert len(first["results"][0]["rows"]) == 1
    assert first["results"][0]["summary"]["status"] == "in progress"
    last = client.post("/api/solve", json={**form(), "steps": total}).json()
    assert not last["steps"]["stepping"]


def test_decimal_places_change_the_table(client):
    three = client.post("/api/solve", json={**form(), "decimals": 3}).json()
    assert three["results"][0]["rows"][0][:2] == ["0", "2.000"]


def test_derivative_override_is_used(client):
    data = solve(client, function="x**3", derivative="7", x0="1")
    assert data["results"][0]["rows"][0][3].startswith("7.0")


@pytest.mark.parametrize(("changes", "message"), [
    ({"function": "abc + "}, "Could not read the function. Example: x**3 - 2*x - 5"),
    ({"x0": "two"}, "x0 must be a number."),
])
def test_bad_input_is_a_readable_400(client, changes, message):
    res = client.post("/api/solve", json=form(**changes))
    assert res.status_code == 400
    assert res.json()["detail"] == message


def test_solver_failure_message_is_shown(client):
    data = solve(client, function="x**2 - 4", x0="0")
    assert "Derivative is zero at x = 0" in data["results"][0]["summary"]["message"]


def test_parse_preview_and_hint(client):
    ok = client.post("/api/parse", json={"function": "x^3 - 2x - 5"}).json()
    assert ok["ok"] and ok["derivative"] == "3*x**2 - 2"
    bad = client.post("/api/parse", json={"function": "x +"}).json()
    assert not bad["ok"] and bad["hint"]


def test_suggest_fills_starting_values_around_a_root(client):
    tip = client.post("/api/suggest", json={"function": "x**3 - 2*x - 5", "scan_from": "-10", "scan_to": "10"}).json()
    lo, hi = sorted((float(tip["x_prev"]), float(tip["x0"])))
    assert lo < ROOT < hi
    assert "every method converges" in tip["message"]


def test_suggest_again_moves_to_the_next_root(client):
    body = {"function": "x**2 - 4", "scan_from": "-10", "scan_to": "10"}
    first = client.post("/api/suggest", json={**body, "index": 0}).json()
    second = client.post("/api/suggest", json={**body, "index": 1}).json()
    assert (float(first["x0"]) < 0) != (float(second["x0"]) < 0)


def test_suggest_reports_repeated_root_and_no_root(client):
    double = client.post("/api/suggest", json={"function": "(x-1)**2", "scan_from": "-10", "scan_to": "10"}).json()
    assert not double["bisection_ok"] and "Bisection cannot be used" in double["message"]
    none = client.post("/api/suggest", json={"function": "x**2 + 1", "scan_from": "-10", "scan_to": "10"}).json()
    assert none["x0"] is None and none["message"].startswith("No root found")


def test_suggested_settings_make_every_method_converge(client):
    tip = client.post("/api/suggest", json={"function": "x*exp(x) - 2", "scan_from": "-10", "scan_to": "10"}).json()
    data = solve(client, function="x*exp(x) - 2", method="all", x0=tip["x0"], x_prev=tip["x_prev"],
                 max_iter=tip["max_iter"])
    assert all(r["converged"] for r in data["results"])


def test_sample_marks_undefined_points(client):
    data = client.post("/api/sample", json={"function": "ln(x)", "lo": -1, "hi": 1}).json()
    assert data["y"][0] is None and data["y"][-1] == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize(("kind", "start", "name"), [
    ("csv", b"Newton-Raphson", "iterations.csv"),
    ("png", b"\x89PNG", "plot.png"),
    ("pdf", b"%PDF", "report.pdf"),
])
def test_exports_download_files(client, kind, start, name):
    res = client.post(f"/api/export/{kind}", json={**form(method="both"), "dark": kind == "png"})
    assert res.status_code == 200
    assert name in res.headers["content-disposition"]
    assert start in res.content[:200]


def test_make_video_uses_every_input(client, tmp_path, monkeypatch):
    calls = {}

    def fake_make_videos(videos, problem, folder, quality, on_result=None):
        calls.update(videos=videos, problem=problem, quality=quality)
        folder.mkdir(parents=True)
        for v in videos:
            (folder / f"{v}.mp4").write_bytes(b"mp4")
            on_result(v, str(folder / f"{v}.mp4"), None)

    monkeypatch.setattr(server, "make_videos", fake_make_videos)
    monkeypatch.setattr(server, "manim_available", lambda: True)
    monkeypatch.setattr(server, "default_video_dir", lambda: tmp_path / "videos")
    monkeypatch.setattr(server, "VIDEO_JOBS", {})
    res = client.post("/api/video", json={**form(function="x² − 2", x0="2", x_prev="1", method="both", tol="0.01"),
                                          "quality": "high"})
    assert res.status_code == 200, res.text
    job_id = res.json()["id"]
    for _ in range(100):
        job = client.get(f"/api/video/{job_id}").json()
        if job["status"] != "rendering":
            break
    assert job["status"] == "done" and job["videos"] == ["newton", "secant", "compare"]
    assert calls["quality"] == "high"
    problem = calls["problem"]
    assert (problem.function, problem.x0, problem.x_prev, problem.tol) == ("x² − 2", 2.0, 1.0, 0.01)
    assert client.get(f"/api/video/{job_id}/newton.mp4").content == b"mp4"
    assert client.get(f"/api/video/{job_id}/other.mp4").status_code == 404


def test_make_video_reports_bad_input_without_rendering(client, monkeypatch):
    monkeypatch.setattr(server, "make_videos", lambda *a, **k: pytest.fail("should not render"))
    res = client.post("/api/video", json={**form(function="(x + 1"), "quality": "low"})
    assert res.status_code == 400
