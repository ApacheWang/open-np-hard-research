from __future__ import annotations

from itertools import combinations
from math import comb

import pytest

from open_np_research.finite import canonical_clauses
from open_np_research.sat3 import brute_force_solve
from open_np_research.three_clause import (
    canonical_clause_count,
    find_unsat_core,
    predicted_unsat_formula_count,
)


def test_recognizes_the_three_core_families() -> None:
    complementary = ((-1,), (1,), (1, 2, 3))
    two_units = ((1,), (-2,), (-1, 2))
    one_unit = ((1,), (-1, -2), (-1, 2))

    assert find_unsat_core(complementary).kind == "complementary-unit-pair"
    assert find_unsat_core(two_units).kind == "two-units-and-binary"
    assert find_unsat_core(one_unit).kind == "one-unit-and-two-binaries"


def test_does_not_classify_nearby_satisfiable_formulas() -> None:
    formulas = (
        (),
        ((1,),),
        ((1,), (2,), (-1, -2, 3)),
        ((1,), (-1, 2), (-1, 3)),
        ((1, 2), (-1, 2), (1, -2)),
    )
    assert all(find_unsat_core(formula) is None for formula in formulas)


@pytest.mark.parametrize(
    "formula, message",
    (
        (((1,), (-1,), (2,), (-2,)), "at most three"),
        (((),), "nonempty"),
        (((0,),), "nonzero integers"),
        (((True,),), "nonzero integers"),
        (((1, 1),), "repeat a variable"),
        (((1, -1),), "repeat a variable"),
        (((1,), (1,)), "duplicate clauses"),
    ),
)
def test_rejects_inputs_outside_the_canonical_contract(
    formula,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        find_unsat_core(formula)


def test_closed_form_matches_brute_force_on_recorded_domain() -> None:
    expected_unsat_by_n = (0, 1, 22, 99)
    total_formula_count = 0
    total_unsat_count = 0

    for variable_count, expected_unsat in enumerate(expected_unsat_by_n):
        clauses = canonical_clauses(variable_count)
        assert canonical_clause_count(variable_count) == len(clauses)

        actual_unsat = 0
        actual_total = 0
        for clause_count in range(min(3, len(clauses)) + 1):
            for formula in combinations(clauses, clause_count):
                classifier_unsat = find_unsat_core(formula) is not None
                brute_force_unsat = brute_force_solve(formula) is None
                assert classifier_unsat == brute_force_unsat
                actual_unsat += int(brute_force_unsat)
                actual_total += 1

        predicted_total = sum(
            comb(len(clauses), clause_count)
            for clause_count in range(min(3, len(clauses)) + 1)
        )
        assert actual_total == predicted_total
        assert actual_unsat == expected_unsat
        assert actual_unsat == predicted_unsat_formula_count(variable_count)
        total_formula_count += actual_total
        total_unsat_count += actual_unsat

    assert total_formula_count == 3050
    assert total_unsat_count == 122
