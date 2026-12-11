"""The API behind the interpolation, integration, linear system, LU and curve fitting pages."""

import pytest
from fastapi.testclient import TestClient

from methods_root_finder.web import server


@pytest.fixture
def client():
    return TestClient(server.app)


def post(client, path, **body):
    res = client.post(f"/api/{path}", json=body)
    assert res.status_code == 200, res.text
    return res.json()


def error(client, path, **body):
    res = client.post(f"/api/{path}", json=body)
    assert res.status_code == 400
    return res.json()["detail"]


def test_interpolation_both_methods(client):
    data = post(client, "interpolate", xs="1, 4, 6", ys="0 1.386294 1.791759", x="2", method="both")
    assert data["value"] == pytest.approx(0.5658444, abs=1e-6)
    assert [r["method"] for r in data["results"]] == ["Newton's divided difference", "Lagrange"]
    assert all(r["value"] == "0.565844" for r in data["results"])
    newton = data["results"][0]
    assert newton["table"]["rows"][0][:5] == ["0", "1.000000", "0.000000", "0.462098", "-0.051873"]
    assert all(len(row) == len(newton["table"]["columns"]) for row in newton["table"]["rows"])
    assert newton["polynomial"].startswith("P(x) = 0 + 0.462098 (x - 1)")
    assert data["expanded"].startswith("P(x) = ")
    assert len(data["curve"]["x"]) == len(data["curve"]["y"]) > 100


def test_interpolation_errors(client):
    assert error(client, "interpolate", xs="1, 1", ys="2, 3", x="0") .startswith("The x values must all be different")
    assert error(client, "interpolate", xs="1, a", ys="2, 3", x="0") == "X values: 'a' is not a number."
    assert error(client, "interpolate", xs="1, 2", ys="2, 3", x="") == "Enter the the x to estimate."


def test_integration_both_rules(client):
    f = "0.2 + 25x - 200x^2 + 675x^3 - 900x^4 + 400x^5"
    data = post(client, "integrate", function=f, a="0", b="0.8", n="4", method="both")
    trap, simp = data["results"]
    assert trap["value"] == pytest.approx(1.4848, abs=1e-4)
    assert simp["value"] == pytest.approx(1.623467, abs=1e-6)
    assert data["exact"] == "1.640533"
    assert trap["table"]["rows"][-1][0] == "Σ" and len(trap["table"]["rows"]) == 6
    assert simp["error"].endswith("%")


def test_integration_errors(client):
    assert "even number" in error(client, "integrate", function="x", a="0", b="1", n="3", method="simpson")
    assert error(client, "integrate", function="ln(x)", a="-1", b="1", n="4") == "f(x) is undefined at x = -1."
    assert error(client, "integrate", function="x +", a="0", b="1", n="4").startswith("Could not read the function")


def test_linear_system_both_methods(client):
    a = "3 -0.1 -0.2\n0.1 7 -0.3\n0.3 -0.2 10"
    data = post(client, "linear-system", a=a, b="7.85, -19.3, 71.4", method="both")
    jac, gs = data["results"]
    assert data["dominant"] and jac["converged"] and gs["converged"]
    assert gs["x"] == ["3.000000", "-2.500000", "7.000000"]
    assert gs["iterations"] < jac["iterations"]
    assert gs["table"]["rows"][1][1:4] == ["2.616667", "-2.794524", "7.005610"]
    assert len(gs["errors"]["iteration"]) == len(gs["errors"]["error"])


def test_linear_system_errors(client):
    assert "must be square" in error(client, "linear-system", a="1 2\n3", b="1 2")
    assert "a11 is zero" in error(client, "linear-system", a="0 1\n1 1", b="1 2")


def test_lu(client):
    data = post(client, "lu", a="3 -0.1 -0.2; 0.1 7 -0.3; 0.3 -0.2 10", b="7.85 -19.3 71.4")
    assert data["x"] == ["3.000000", "-2.500000", "7.000000"]
    assert data["upper"][2][2] == "10.012042"
    assert data["lower"][2][1] == "-0.027130"
    assert len(data["steps"]) == 3 and data["steps"][0]["text"].startswith("m21 = 0.033333")
    assert data["check"] < 1e-9


def test_lu_zero_pivot(client):
    assert "Zero pivot" in error(client, "lu", a="0 1\n1 1", b="1 2")


@pytest.mark.parametrize(("model", "coefficients"), [
    ("linear", [["a0", "0.071429"], ["a1", "0.839286"]]),
    ("polynomial", None),
    ("exponential", None),
    ("power", None),
])
def test_fit_models(client, model, coefficients):
    data = post(client, "fit", xs="1 2 3 4 5 6 7", ys="0.5 2.5 2 4 3.5 6 5.5", model=model, degree="2")
    if coefficients:
        assert data["coefficients"] == coefficients
        assert data["r2"] == "0.868318"
    assert data["equation"].startswith("y = ")
    assert all(len(row) == len(data["table"]["columns"]) for row in data["table"]["rows"])
    assert (data["normal"] is not None) == (model == "polynomial")
    assert any(y is not None for y in data["curve"]["y"])


def test_fit_errors(client):
    assert "positive" in error(client, "fit", xs="1 2 3", ys="1 -2 3", model="exponential")
    assert error(client, "fit", xs="1 2", ys="1 2", model="nope") == "Unknown model."
