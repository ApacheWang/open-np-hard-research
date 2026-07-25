"""Independent formula representation, truth-table oracle, and strict sDP."""

from __future__ import annotations

import json
from collections import Counter
from typing import Mapping

Literal = int
Clause = frozenset[Literal]
Formula = frozenset[Clause]

def canonical_clause(clause: Clause) -> list[int]:
    return sorted(clause, key=lambda literal: (abs(literal), literal < 0))


def canonical_formula(formula: Formula) -> list[list[int]]:
    return sorted(
        (canonical_clause(clause) for clause in formula),
        key=lambda clause: tuple((abs(literal), literal < 0) for literal in clause),
    )


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def variables(formula: Formula) -> tuple[int, ...]:
    return tuple(sorted({abs(literal) for clause in formula for literal in clause}))


def deficiency(formula: Formula) -> int:
    return len(formula) - len(variables(formula))


def literal_true(literal: int, assignment: Mapping[int, bool]) -> bool:
    return assignment[abs(literal)] == (literal > 0)


def formula_satisfied(formula: Formula, assignment: Mapping[int, bool]) -> bool:
    return all(any(literal_true(literal, assignment) for literal in clause) for clause in formula)


def first_model(formula: Formula) -> dict[int, bool] | None:
    vars_ = variables(formula)
    for mask in range(1 << len(vars_)):
        assignment = {
            variable: bool(mask & (1 << index))
            for index, variable in enumerate(vars_)
        }
        if formula_satisfied(formula, assignment):
            return assignment
    return None


def minimally_unsatisfiable(formula: Formula) -> tuple[bool, dict[str, object]]:
    model = first_model(formula)
    if model is not None:
        return False, {"status": "sat", "model": {str(k): v for k, v in model.items()}}
    deletion_models: list[dict[str, object]] = []
    for removed in sorted(formula, key=lambda clause: tuple(canonical_clause(clause))):
        remaining = frozenset(clause for clause in formula if clause != removed)
        witness = first_model(remaining)
        if witness is None:
            return False, {
                "status": "unsat-not-minimal",
                "redundant_clause": canonical_clause(removed),
            }
        deletion_models.append(
            {
                "removed_clause": canonical_clause(removed),
                "model": {str(k): v for k, v in witness.items()},
            }
        )
    return True, {"status": "minimally-unsat", "deletion_models": deletion_models}


def literal_counts(formula: Formula) -> Counter[int]:
    return Counter(literal for clause in formula for literal in clause)


def independent_sdp(formula: Formula, literal: int) -> Formula | None:
    counts = literal_counts(formula)
    if counts[literal] != 1 or counts[-literal] == 0:
        return None
    main = next(clause for clause in formula if literal in clause)
    sides = [clause for clause in formula if -literal in clause]
    untouched = {clause for clause in formula if literal not in clause and -literal not in clause}
    prefix = set(main) - {literal}
    resolvents: set[Clause] = set()
    for side in sides:
        merged = prefix | (set(side) - {-literal})
        if any(-item in merged for item in merged):
            return None
        resolvent = frozenset(merged)
        if resolvent in resolvents or resolvent in untouched:
            return None
        resolvents.add(resolvent)
    result = frozenset(untouched | resolvents)
    if len(result) != len(formula) - 1:
        return None
    if len(variables(result)) != len(variables(formula)) - 1:
        return None
    if deficiency(result) != deficiency(formula):
        return None
    return result


