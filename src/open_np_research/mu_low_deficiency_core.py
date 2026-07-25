"""Certified low-deficiency minimal-unsatisfiability normal forms.

The certificate is sound by direct verification of strict singular
Davis--Putnam steps and reconstructed clause-deletion witnesses. Completeness
for deficiency one and two is an attributed literature result documented in
``foundations/minimal-unsat-low-deficiency.md`` and tracked by issue #7.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

Clause = tuple[int, ...]
Formula = tuple[Clause, ...]
Assignment = dict[int, bool]


def _literal_key(literal: int) -> tuple[int, bool]:
    return (abs(literal), literal < 0)


def _clause_key(clause: Clause) -> tuple[tuple[int, bool], ...]:
    return tuple(_literal_key(literal) for literal in clause)


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=True,
        sort_keys=True,
        separators=(",", ":"),
    )


def _formula_data(formula: Formula) -> list[list[int]]:
    return [list(clause) for clause in formula]


def _formula_sha256(formula: Formula) -> str:
    return hashlib.sha256(
        _canonical_json(_formula_data(formula)).encode("utf-8")
    ).hexdigest()


def normalize_clause(clause: Iterable[int]) -> Clause:
    literals = tuple(clause)
    if any(type(literal) is not int or literal == 0 for literal in literals):
        raise ValueError("literals must be nonzero integers other than bool")
    variables = [abs(literal) for literal in literals]
    if len(set(variables)) != len(variables):
        raise ValueError("a clause may not repeat a variable or contain a tautology")
    return tuple(sorted(literals, key=_literal_key))


def normalize_formula(formula: Iterable[Iterable[int]]) -> Formula:
    clauses = tuple(normalize_clause(clause) for clause in formula)
    if len(set(clauses)) != len(clauses):
        raise ValueError("duplicate clauses are not allowed")
    return tuple(sorted(clauses, key=_clause_key))


def variables(formula: Formula) -> tuple[int, ...]:
    return tuple(
        sorted(
            {
                abs(literal)
                for clause in formula
                for literal in clause
            }
        )
    )


def deficiency(formula: Formula) -> int:
    return len(formula) - len(variables(formula))


def satisfies_clause(clause: Clause, assignment: Mapping[int, bool]) -> bool:
    return any(
        assignment.get(abs(literal)) == (literal > 0)
        for literal in clause
    )


def satisfies(formula: Formula, assignment: Mapping[int, bool]) -> bool:
    return all(satisfies_clause(clause, assignment) for clause in formula)


def _literal_truth_to_variable(literal: int, truth: bool) -> bool:
    return truth if literal > 0 else not truth


def _literal_counts(formula: Formula) -> Counter[int]:
    return Counter(literal for clause in formula for literal in clause)


def singular_literals(formula: Formula) -> tuple[int, ...]:
    counts = _literal_counts(formula)
    candidates = [
        literal
        for literal, count in counts.items()
        if count == 1 and counts[-literal] >= 1
    ]
    return tuple(sorted(candidates, key=_literal_key))


@dataclass(frozen=True)
class SingularDPStep:
    variable: int
    main_literal: int
    main_clause: Clause
    side_clauses: tuple[Clause, ...]
    resolvents: tuple[Clause, ...]
    untouched_clauses: tuple[Clause, ...]
    before_sha256: str
    after_sha256: str
    before_clause_count: int
    after_clause_count: int
    before_variable_count: int
    after_variable_count: int
    deficiency: int

    def data(self) -> dict[str, object]:
        return {
            "variable": self.variable,
            "main_literal": self.main_literal,
            "main_clause": list(self.main_clause),
            "side_clauses": [list(clause) for clause in self.side_clauses],
            "resolvents": [list(clause) for clause in self.resolvents],
            "untouched_clauses": [
                list(clause) for clause in self.untouched_clauses
            ],
            "before_sha256": self.before_sha256,
            "after_sha256": self.after_sha256,
            "before_clause_count": self.before_clause_count,
            "after_clause_count": self.after_clause_count,
            "before_variable_count": self.before_variable_count,
            "after_variable_count": self.after_variable_count,
            "deficiency": self.deficiency,
        }


def strict_singular_dp(
    formula: Formula,
    main_literal: int,
) -> tuple[Formula, SingularDPStep]:
    counts = _literal_counts(formula)
    if counts[main_literal] != 1 or counts[-main_literal] < 1:
        raise ValueError("main_literal is not singular with an opposite side")

    variable = abs(main_literal)
    main_clause = next(
        clause for clause in formula if main_literal in clause
    )
    side_clauses = tuple(
        clause for clause in formula if -main_literal in clause
    )
    untouched = tuple(
        clause
        for clause in formula
        if main_literal not in clause and -main_literal not in clause
    )

    main_remainder = set(main_clause)
    main_remainder.remove(main_literal)
    resolvents: list[Clause] = []
    for side_clause in side_clauses:
        literals = main_remainder | (set(side_clause) - {-main_literal})
        if any(-literal in literals for literal in literals):
            raise ValueError("singular DP would create a tautological resolvent")
        resolvent = normalize_clause(literals)
        resolvents.append(resolvent)

    if len(set(resolvents)) != len(resolvents):
        raise ValueError("singular DP would contract duplicate resolvents")
    if set(resolvents) & set(untouched):
        raise ValueError("singular DP would contract an existing clause")

    after = normalize_formula((*untouched, *resolvents))
    before_variables = variables(formula)
    after_variables = variables(after)
    before_deficiency = deficiency(formula)

    if variable in after_variables:
        raise ValueError("eliminated variable remains after singular DP")
    if len(after) != len(formula) - 1:
        raise ValueError("strict singular DP must remove exactly one clause")
    if len(after_variables) != len(before_variables) - 1:
        raise ValueError("strict singular DP must remove exactly one variable")
    if deficiency(after) != before_deficiency:
        raise ValueError("strict singular DP must preserve deficiency")

    step = SingularDPStep(
        variable=variable,
        main_literal=main_literal,
        main_clause=main_clause,
        side_clauses=side_clauses,
        resolvents=tuple(resolvents),
        untouched_clauses=untouched,
        before_sha256=_formula_sha256(formula),
        after_sha256=_formula_sha256(after),
        before_clause_count=len(formula),
        after_clause_count=len(after),
        before_variable_count=len(before_variables),
        after_variable_count=len(after_variables),
        deficiency=before_deficiency,
    )
    return after, step


