"""Independent canonical generator and truth-table oracle."""
from __future__ import annotations

import itertools
import json
from typing import Iterable, Mapping, Sequence

Clause = tuple[int, ...]
Formula = tuple[Clause, ...]


def canonical_json(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=True,
        sort_keys=True,
        separators=(",", ":"),
    )


def literal_key(literal: int) -> tuple[int, bool]:
    return (abs(literal), literal < 0)


def ordered_clause(clause: Iterable[int]) -> Clause:
    return tuple(sorted(clause, key=literal_key))


def ordered_formula(clauses: Iterable[Iterable[int]]) -> Formula:
    return tuple(
        sorted(
            (ordered_clause(clause) for clause in clauses),
            key=lambda clause: tuple(literal_key(literal) for literal in clause),
        )
    )


def formula_data(formula: Formula) -> list[list[int]]:
    return [list(clause) for clause in formula]


def canonical_clauses(variable_count: int) -> tuple[Clause, ...]:
    clauses: list[Clause] = []
    variables = range(1, variable_count + 1)
    for width in range(1, min(3, variable_count) + 1):
        for selected in itertools.combinations(variables, width):
            for sign_bits in range(1 << width):
                clauses.append(
                    tuple(
                        variable
                        if sign_bits & (1 << offset)
                        else -variable
                        for offset, variable in enumerate(selected)
                    )
                )
    return tuple(clauses)


def iter_formulas(variable_count: int) -> Iterable[Formula]:
    clauses = canonical_clauses(variable_count)
    for size in range(min(4, len(clauses)) + 1):
        yield from itertools.combinations(clauses, size)


def formula_variables(formula: Formula) -> tuple[int, ...]:
    return tuple(
        sorted(
            {
                abs(literal)
                for clause in formula
                for literal in clause
            }
        )
    )


def assignment_from_mask(
    variables: Sequence[int],
    mask: int,
) -> dict[int, bool]:
    return {
        variable: bool(mask & (1 << offset))
        for offset, variable in enumerate(variables)
    }


def evaluates_true(
    formula: Formula,
    assignment: Mapping[int, bool],
) -> bool:
    return all(
        any(
            assignment[abs(literal)] == (literal > 0)
            for literal in clause
        )
        for clause in formula
    )


def truth_table_solve(formula: Formula) -> dict[int, bool] | None:
    variables = formula_variables(formula)
    for mask in range(1 << len(variables)):
        assignment = assignment_from_mask(variables, mask)
        if evaluates_true(formula, assignment):
            return assignment
    return None


def model_data(model: Mapping[int, bool] | None) -> dict[str, bool] | None:
    if model is None:
        return None
    return {
        str(variable): model[variable]
        for variable in sorted(model)
    }


