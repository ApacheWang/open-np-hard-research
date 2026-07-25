"""Independent structural classifier and orbit helpers."""
from __future__ import annotations

import itertools
from math import comb
from typing import Any, Mapping, Sequence

from verify_common import (
    Clause,
    Formula,
    formula_data,
    formula_variables,
    ordered_formula,
    truth_table_solve,
)

KINDS = (
    "complementary-unit-pair",
    "two-units-and-binary",
    "one-unit-and-two-binaries",
    "unit-lift",
    "binary-square",
    "binary-cycle",
)


def three_clause_core(formula: Formula) -> dict[str, Any] | None:
    units = {
        clause[0]: clause
        for clause in formula
        if len(clause) == 1
    }
    opposite_variables = sorted(
        {
            abs(literal)
            for literal in units
            if -literal in units
        }
    )
    if opposite_variables:
        variable = opposite_variables[0]
        core = ordered_formula(((-variable,), (variable,)))
        return {
            "kind": "complementary-unit-pair",
            "core": formula_data(core),
        }

    if len(formula) != 3:
        return None

    unit_literals = [
        clause[0]
        for clause in formula
        if len(clause) == 1
    ]
    nonunits = [
        frozenset(clause)
        for clause in formula
        if len(clause) > 1
    ]

    if len(unit_literals) == 2 and len(nonunits) == 1:
        first, second = unit_literals
        if (
            abs(first) != abs(second)
            and nonunits[0] == frozenset((-first, -second))
        ):
            core = ordered_formula(
                ((first,), (second,), tuple(nonunits[0]))
            )
            return {
                "kind": "two-units-and-binary",
                "core": formula_data(core),
            }

    if len(unit_literals) == 1 and len(nonunits) == 2:
        unit = unit_literals[0]
        residuals: list[int] = []
        for clause in nonunits:
            if len(clause) != 2 or -unit not in clause:
                break
            residual = clause - {-unit}
            if len(residual) != 1:
                break
            residuals.append(next(iter(residual)))
        if (
            len(residuals) == 2
            and residuals[0] == -residuals[1]
            and abs(residuals[0]) != abs(unit)
        ):
            core = ordered_formula(
                (
                    (unit,),
                    (-unit, residuals[0]),
                    (-unit, residuals[1]),
                )
            )
            return {
                "kind": "one-unit-and-two-binaries",
                "core": formula_data(core),
            }
    return None


def smaller_core(formula: Formula) -> dict[str, Any] | None:
    for size in (2, 3):
        for subset in itertools.combinations(formula, size):
            witness = three_clause_core(subset)
            if witness is not None:
                return witness
    return None


def unit_lift_core(formula: Formula) -> dict[str, Any] | None:
    for unit_index, unit_clause in enumerate(formula):
        if len(unit_clause) != 1:
            continue
        unit = unit_clause[0]
        residual: list[Clause] = []
        lifted: list[int] = []
        candidate = True
        for index, clause in enumerate(formula):
            if index == unit_index:
                continue
            if unit in clause:
                candidate = False
                break
            reduced = tuple(
                literal
                for literal in clause
                if literal != -unit
            )
            if not reduced:
                candidate = False
                break
            if len(reduced) != len(clause):
                lifted.append(index)
            residual.append(reduced)
        if not candidate or not lifted:
            continue
        if len({frozenset(clause) for clause in residual}) != 3:
            continue
        residual_formula = tuple(residual)
        residual_witness = three_clause_core(residual_formula)
        if residual_witness is None:
            continue
        residual_core = {
            frozenset(clause)
            for clause in residual_witness["core"]
        }
        if residual_core != {
            frozenset(clause)
            for clause in residual_formula
        }:
            continue
        return {
            "kind": "unit-lift",
            "core": formula_data(ordered_formula(formula)),
            "distinguished_unit": unit,
            "residual_kind": residual_witness["kind"],
            "lifted_clause_indexes": lifted,
        }
    return None


def clauses_conflict(first: Clause, second: Clause) -> bool:
    return any(-literal in second for literal in first)


def binary_cover_core(formula: Formula) -> dict[str, Any] | None:
    if any(len(clause) != 2 for clause in formula):
        return None
    if not all(
        clauses_conflict(first, second)
        for first, second in itertools.combinations(formula, 2)
    ):
        return None
    variable_count = len(formula_variables(formula))
    if variable_count == 2:
        kind = "binary-square"
    elif variable_count == 3:
        kind = "binary-cycle"
    else:
        return None
    return {
        "kind": kind,
        "core": formula_data(ordered_formula(formula)),
    }


def structural_witness(formula: Formula) -> dict[str, Any] | None:
    witness = smaller_core(formula)
    if witness is not None or len(formula) < 4:
        return witness
    return unit_lift_core(formula) or binary_cover_core(formula)


def witness_formula(witness: Mapping[str, Any]) -> Formula:
    return tuple(
        tuple(int(literal) for literal in clause)
        for clause in witness["core"]
    )


def witness_is_valid(
    formula: Formula,
    witness: Mapping[str, Any],
) -> bool:
    formula_clauses = {
        frozenset(clause)
        for clause in formula
    }
    core = witness_formula(witness)
    if not {
        frozenset(clause)
        for clause in core
    }.issubset(formula_clauses):
        return False
    return truth_table_solve(core) is None


def is_minimal_unsat(formula: Formula) -> bool:
    return (
        truth_table_solve(formula) is None
        and all(
            truth_table_solve(formula[:index] + formula[index + 1 :])
            is not None
            for index in range(len(formula))
        )
    )


def transform_formula(
    formula: Formula,
    variables: Sequence[int],
    target_permutation: Sequence[int],
    flips: Sequence[int],
) -> Formula:
    variable_map = {
        variable: target_permutation[index]
        for index, variable in enumerate(variables)
    }
    flip_map = {
        variable: flips[index]
        for index, variable in enumerate(variables)
    }
    return ordered_formula(
        tuple(
            (
                (1 if literal > 0 else -1)
                * flip_map[abs(literal)]
                * variable_map[abs(literal)]
            )
            for literal in clause
        )
        for clause in formula
    )


def orbit_representative(formula: Formula) -> Formula:
    variables = formula_variables(formula)
    target_variables = tuple(range(1, len(variables) + 1))
    return min(
        transform_formula(formula, variables, permutation, flips)
        for permutation in itertools.permutations(target_variables)
        for flips in itertools.product((-1, 1), repeat=len(variables))
    )


def canonical_clause_count(variable_count: int) -> int:
    return sum(
        (2**width) * comb(variable_count, width)
        for width in range(1, min(3, variable_count) + 1)
    )


def predicted_formula_count(variable_count: int) -> int:
    clause_count = canonical_clause_count(variable_count)
    return sum(
        comb(clause_count, size)
        for size in range(min(4, clause_count) + 1)
    )


def predicted_minimal_four_core_count(variable_count: int) -> int:
    # One binary square for every two-variable set, and 242 three-variable
    # cores (236 unit lifts plus six binary cycles) for every triple.
    return comb(variable_count, 2) + 242 * comb(variable_count, 3)
