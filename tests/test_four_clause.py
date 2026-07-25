from __future__ import annotations

from itertools import combinations

import pytest

from open_np_research.finite import canonical_clauses
from open_np_research.four_clause import (
    find_unsat_core,
    predicted_minimal_four_core_count,
)
from open_np_research.sat3 import brute_force_solve


def test_recognizes_new_minimal_four_clause_families() -> None:
    lifted_two_units = ((1,), (-1, 2), (3,), (-2, -3))
    lifted_one_unit = ((1,), (-1, 2), (-1, -2, 3), (-1, -2, -3))
    square = ((1, 2), (1, -2), (-1, 2), (-1, -2))
    cycle = ((1, 2), (1, -2), (-1, 3), (-1, -3))

    first = find_unsat_core(lifted_two_units)
    second = find_unsat_core(lifted_one_unit)
    assert first is not None and first.kind == "unit-lift"
    assert first.distinguished_unit == 1
    assert first.residual_kind == "two-units-and-binary"
    assert second is not None and second.kind == "unit-lift"
    assert second.residual_kind == "one-unit-and-two-binaries"
    assert find_unsat_core(square).kind == "binary-square"
    assert find_unsat_core(cycle).kind == "binary-cycle"


def test_prefers_an_existing_smaller_unsat_core() -> None:
    formula = ((1,), (-1,), (2, 3), (-2, -3))
    core = find_unsat_core(formula)
    assert core is not None
    assert core.kind == "complementary-unit-pair"
    assert len(core.clauses) == 2


def test_nearby_four_clause_formulas_remain_satisfiable() -> None:
    formulas = (
        ((1, 2), (1, -2), (-1, 3), (-1, 4)),
        ((1,), (-1, 2), (3,), (2, -3)),
        ((1,), (2,), (3,), (-1, -2, 4)),
    )
    assert all(find_unsat_core(formula) is None for formula in formulas)
    assert all(brute_force_solve(formula) is not None for formula in formulas)


@pytest.mark.parametrize(
    "formula, message",
    (
        (((1,), (2,), (3,), (4,), (5,)), "at most four"),
        (((),), "nonempty"),
        (((0,),), "nonzero integers"),
        (((True,),), "nonzero integers"),
        (((1, 1),), "repeat a variable"),
        (((1, -1),), "repeat a variable"),
        (((1,), (1,)), "duplicate clauses"),
    ),
)
def test_rejects_inputs_outside_the_four_clause_contract(
    formula,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        find_unsat_core(formula)


def test_classifier_matches_brute_force_through_three_declared_variables() -> None:
    expected = {
        0: (1, 0),
        1: (4, 1),
        2: (163, 72),
        3: (17902, 1661),
    }
    for variable_count, (expected_total, expected_unsat) in expected.items():
        clauses = canonical_clauses(variable_count)
        total = unsat = 0
        for size in range(min(4, len(clauses)) + 1):
            for formula in combinations(clauses, size):
                oracle_unsat = brute_force_solve(formula) is None
                classifier_unsat = find_unsat_core(formula) is not None
                assert classifier_unsat == oracle_unsat
                total += 1
                unsat += int(oracle_unsat)
        assert total == expected_total
        assert unsat == expected_unsat


def test_minimal_four_core_closed_form() -> None:
    assert [
        predicted_minimal_four_core_count(variable_count)
        for variable_count in range(6)
    ] == [0, 0, 1, 245, 974, 2430]
    with pytest.raises(ValueError, match="nonnegative"):
        predicted_minimal_four_core_count(-1)
