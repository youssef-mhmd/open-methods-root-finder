"""Jacobi, Gauss-Seidel and LU decomposition, against known answers."""

import pytest

from methods_root_finder.core.linear_systems import gauss_seidel, is_diagonally_dominant, jacobi
from methods_root_finder.core.lu import back_substitution, forward_substitution, lu_decompose, lu_solve

# Chapra, Examples 9.5, 10.1, 10.2 and 11.3: the solution is x = (3, -2.5, 7)
A = [[3, -0.1, -0.2], [0.1, 7, -0.3], [0.3, -0.2, 10]]
B = [7.85, -19.3, 71.4]
SOLUTION = [3.0, -2.5, 7.0]


def test_gauss_seidel_first_iteration_and_answer():
    result = gauss_seidel(A, B)
    assert result.steps[0].x == pytest.approx([2.616667, -2.794524, 7.005610], abs=1e-6)
    assert result.converged and result.x == pytest.approx(SOLUTION, abs=1e-6)
    assert result.diagonally_dominant


def test_jacobi_first_iteration_and_answer():
    result = jacobi(A, B)
    assert result.steps[0].x == pytest.approx([2.616667, -2.757143, 7.14], abs=1e-6)
    assert result.converged and result.x == pytest.approx(SOLUTION, abs=1e-6)


def test_gauss_seidel_needs_fewer_iterations_than_jacobi():
    assert len(gauss_seidel(A, B).steps) < len(jacobi(A, B).steps)


def test_stops_at_the_tolerance():
    result = jacobi(A, B, tol=1.0)
    assert result.converged and result.steps[-1].max_error <= 1.0
    assert all(s.max_error > 1.0 for s in result.steps[:-1] if s.max_error is not None)


def test_not_diagonally_dominant_system_diverges():
    a = [[1, 3], [4, 1]]  # the same system with its rows swapped would converge
    result = jacobi(a, [5, 6])
    assert not is_diagonally_dominant(a)
    assert not result.converged and "not diagonally dominant" in result.message
    assert abs(result.steps[-1].x[0]) > abs(result.steps[0].x[0]) * 1e6  # the iterates run away
    assert gauss_seidel([[4, 1], [1, 3]], [6, 5]).converged


def test_zero_on_the_diagonal_is_explained():
    with pytest.raises(ValueError, match="a11 is zero"):
        jacobi([[0, 1], [1, 1]], [1, 2])


def test_starting_guess_is_used():
    result = gauss_seidel(A, B, x0=SOLUTION)
    assert len(result.steps) == 1 and result.converged


@pytest.mark.parametrize(("a", "b", "message"), [
    ([[1, 2], [3]], [1, 2], "must be square"),
    ([[1, 2], [3, 4]], [1], "b needs 2 numbers"),
])
def test_bad_shapes_are_explained(a, b, message):
    with pytest.raises(ValueError, match=message):
        jacobi(a, b)
    with pytest.raises(ValueError, match=message):
        lu_solve(a, b)


def test_lu_factors_match_the_textbook():
    lower, upper, steps = lu_decompose(A)
    assert upper[1][1] == pytest.approx(7.00333, abs=1e-5)
    assert upper[1][2] == pytest.approx(-0.293333, abs=1e-6)
    assert upper[2][2] == pytest.approx(10.0120, abs=1e-4)
    assert lower[1][0] == pytest.approx(0.0333333, abs=1e-7)
    assert lower[2][0] == pytest.approx(0.1, abs=1e-7)
    assert lower[2][1] == pytest.approx(-0.0271300, abs=1e-7)
    assert [(s.row, s.pivot_row) for s in steps] == [(1, 0), (2, 0), (2, 1)]
    for i in range(3):  # L U gives back A
        for j in range(3):
            assert sum(lower[i][k] * upper[k][j] for k in range(3)) == pytest.approx(A[i][j])


def test_lu_solve_forward_and_back():
    result = lu_solve(A, B)
    assert result.y == pytest.approx([7.85, -19.5617, 70.0843], abs=1e-4)
    assert result.x == pytest.approx(SOLUTION, abs=1e-9)
    assert forward_substitution(result.lower, B) == result.y
    assert back_substitution(result.upper, result.y) == result.x


def test_lu_zero_pivot_is_explained():
    with pytest.raises(ValueError, match="Zero pivot in row 1"):
        lu_solve([[0, 1], [1, 1]], [1, 2])
    with pytest.raises(ValueError, match="singular"):
        lu_solve([[1, 2], [2, 4]], [1, 2])
