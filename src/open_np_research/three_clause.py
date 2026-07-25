from __future__ import annotations

from dataclasses import dataclass
from math import comb
from typing import Literal

from .sat3 import Formula

CoreKind = Literal[
    "complementary-unit-pair",
    "two-units-and-binary",
    "one-unit-and-two-binaries",
]


@dataclass(frozen=True)
class UnsatCore:
    """A classified unsatisfiable subformula with at most three clauses."""

    kind: CoreKind
    clauses: Formula


def _literal_order(literal: int) -> tuple[int, bool]:
    return (abs(literal), literal < 0)


def _clause_order(clause: tuple[int, ...]) -> tuple[tuple[int, bool], ...]:
    return tuple(_literal_order(literal) for literal in clause)


def _ordered_formula(clauses: list[tuple[int, ...]]) -> Formula:
    return tuple(
        sorted(
            (
                tuple(sorted(clause, key=_literal_order))
                for clause in clauses
            ),
            key=_clause_order,
        )
    )


def _validate_canonical_formula(formula: Formula) -> None:
    if len(formula) > 3:
        raise ValueError("classification accepts at most three clauses")

    seen_clauses: set[frozenset[int]] = set()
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

        clause_key = frozenset(clause)
        if clause_key in seen_clauses:
            raise ValueError("duplicate clauses are not canonical")
        seen_clauses.add(clause_key)


def find_unsat_core(formula: Formula) -> UnsatCore | None:
    """Return the classified UNSAT core, or ``None`` when the formula is SAT.

    The input must be a canonical clause-set with at most three clauses: every
    clause is nonempty, no variable occurs twice in one clause, tautologies are
    absent, and clauses are distinct. Under that contract the three structural
    patterns are a complete satisfiability decision procedure.
    """

    _validate_canonical_formula(formula)

    unit_literals = {
        clause[0]: clause
        for clause in formula
        if len(clause) == 1
    }
    for literal in sorted(unit_literals, key=_literal_order):
        if -literal in unit_literals:
            return UnsatCore(
                kind="complementary-unit-pair",
                clauses=_ordered_formula(
                    [unit_literals[literal], unit_literals[-literal]]
                ),
            )

    if len(formula) != 3:
        return None

    unit_clauses = [clause for clause in formula if len(clause) == 1]
    nonunit_clauses = [clause for clause in formula if len(clause) != 1]

    if len(unit_clauses) == 2 and len(nonunit_clauses) == 1:
        first, second = (clause[0] for clause in unit_clauses)
        if (
            abs(first) != abs(second)
            and frozenset(nonunit_clauses[0]) == frozenset((-first, -second))
        ):
            return UnsatCore(
                kind="two-units-and-binary",
                clauses=_ordered_formula([*unit_clauses, nonunit_clauses[0]]),
            )

    if len(unit_clauses) == 1 and len(nonunit_clauses) == 2:
        unit = unit_clauses[0][0]
        if all(
            len(clause) == 2 and -unit in clause
            for clause in nonunit_clauses
        ):
            residual_literals = [
                next(literal for literal in clause if literal != -unit)
                for clause in nonunit_clauses
            ]
            if (
                residual_literals[0] == -residual_literals[1]
                and abs(residual_literals[0]) != abs(unit)
            ):
                return UnsatCore(
                    kind="one-unit-and-two-binaries",
                    clauses=_ordered_formula([unit_clauses[0], *nonunit_clauses]),
                )

    return None


def canonical_clause_count(variable_count: int) -> int:
    """Number of nonempty canonical clauses of width at most three."""

    if variable_count < 0:
        raise ValueError("variable_count must be nonnegative")
    return sum(
        (2**width) * comb(variable_count, width)
        for width in range(1, min(3, variable_count) + 1)
    )


def predicted_unsat_formula_count(variable_count: int) -> int:
    """Closed-form UNSAT count for canonical formulas with <= 3 clauses."""

    if variable_count < 0:
        raise ValueError("variable_count must be nonnegative")
    clause_count = canonical_clause_count(variable_count)
    return (
        variable_count * (clause_count - 1)
        + 4 * variable_count * (variable_count - 1)
    )
