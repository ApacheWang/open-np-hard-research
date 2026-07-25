from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import comb
from typing import Literal

from .sat3 import Formula
from .three_clause import UnsatCore as ThreeClauseCore
from .three_clause import find_unsat_core as find_three_clause_core

FourClauseKind = Literal[
    "complementary-unit-pair",
    "two-units-and-binary",
    "one-unit-and-two-binaries",
    "unit-lift",
    "binary-square",
    "binary-cycle",
]


@dataclass(frozen=True)
class FourClauseCore:
    """A structural UNSAT witness for a canonical formula with <= 4 clauses."""

    kind: FourClauseKind
    clauses: Formula
    distinguished_unit: int | None = None
    residual_kind: str | None = None
    lifted_clause_indexes: tuple[int, ...] = ()


def _literal_order(literal: int) -> tuple[int, bool]:
    return (abs(literal), literal < 0)


def _clause_order(clause: tuple[int, ...]) -> tuple[tuple[int, bool], ...]:
    return tuple(_literal_order(literal) for literal in clause)


def _ordered_formula(clauses: Formula) -> Formula:
    return tuple(
        sorted(
            (tuple(sorted(clause, key=_literal_order)) for clause in clauses),
            key=_clause_order,
        )
    )


def _validate_canonical_formula(formula: Formula) -> None:
    if len(formula) > 4:
        raise ValueError("classification accepts at most four clauses")

    seen: set[frozenset[int]] = set()
    for clause in formula:
        if not clause:
            raise ValueError("clauses must be nonempty")
        if any(type(literal) is not int or literal == 0 for literal in clause):
            raise ValueError("literals must be nonzero integers other than bool")
        variables = [abs(literal) for literal in clause]
        if len(set(variables)) != len(variables):
            raise ValueError(
                "a canonical clause cannot repeat a variable or be tautological"
            )
        key = frozenset(clause)
        if key in seen:
            raise ValueError("duplicate clauses are not canonical")
        seen.add(key)


def _from_three_clause(core: ThreeClauseCore) -> FourClauseCore:
    return FourClauseCore(kind=core.kind, clauses=core.clauses)


def _smaller_core(formula: Formula) -> FourClauseCore | None:
    if len(formula) <= 3:
        core = find_three_clause_core(formula)
        return None if core is None else _from_three_clause(core)

    for size in (2, 3):
        for subset in combinations(formula, size):
            core = find_three_clause_core(subset)
            if core is not None:
                return _from_three_clause(core)
    return None


def _unit_lift_core(formula: Formula) -> FourClauseCore | None:
    for unit_index, unit_clause in enumerate(formula):
        if len(unit_clause) != 1:
            continue
        unit = unit_clause[0]
        residual: list[tuple[int, ...]] = []
        lifted: list[int] = []
        candidate = True
        for index, clause in enumerate(formula):
            if index == unit_index:
                continue
            if unit in clause:
                candidate = False
                break
            reduced = tuple(literal for literal in clause if literal != -unit)
            if not reduced:
                candidate = False
                break
            if len(reduced) != len(clause):
                lifted.append(index)
            residual.append(reduced)
        if not candidate or not lifted:
            continue

        residual_formula = tuple(residual)
        if len({frozenset(clause) for clause in residual_formula}) != 3:
            continue
        residual_core = find_three_clause_core(residual_formula)
        if residual_core is None or len(residual_core.clauses) != 3:
            continue
        if {
            frozenset(clause) for clause in residual_core.clauses
        } != {
            frozenset(clause) for clause in residual_formula
        }:
            continue
        return FourClauseCore(
            kind="unit-lift",
            clauses=_ordered_formula(formula),
            distinguished_unit=unit,
            residual_kind=residual_core.kind,
            lifted_clause_indexes=tuple(lifted),
        )
    return None


def _clauses_conflict(first: tuple[int, ...], second: tuple[int, ...]) -> bool:
    return any(-literal in second for literal in first)


def _binary_cover_core(formula: Formula) -> FourClauseCore | None:
    if any(len(clause) != 2 for clause in formula):
        return None
    if not all(
        _clauses_conflict(first, second)
        for first, second in combinations(formula, 2)
    ):
        return None

    variable_count = len(
        {abs(literal) for clause in formula for literal in clause}
    )
    if variable_count == 2:
        kind: FourClauseKind = "binary-square"
    elif variable_count == 3:
        kind = "binary-cycle"
    else:
        return None
    return FourClauseCore(kind=kind, clauses=_ordered_formula(formula))


def find_unsat_core(formula: Formula) -> FourClauseCore | None:
    """Classify canonical CNFs with at most four clauses.

    The result is complete under the same nonempty, distinct, non-tautological
    clause-set assumptions as the three-clause theorem.  ``None`` therefore
    means SAT within that promised input class.
    """

    _validate_canonical_formula(formula)
    smaller = _smaller_core(formula)
    if smaller is not None or len(formula) < 4:
        return smaller
    return _unit_lift_core(formula) or _binary_cover_core(formula)


def predicted_minimal_four_core_count(variable_count: int) -> int:
    """Count minimal four-clause cores in the canonical width-3 family."""

    if variable_count < 0:
        raise ValueError("variable_count must be nonnegative")
    return comb(variable_count, 2) + 242 * comb(variable_count, 3)
