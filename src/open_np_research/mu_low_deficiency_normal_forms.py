"""Normal forms for minimally unsatisfiable clause-sets of deficiency two."""

from __future__ import annotations

from collections import Counter

from .mu_low_deficiency_core import (
    Clause,
    Formula,
    _clause_key,
    _literal_key,
    deficiency,
    normalize_clause,
    variables,
)

def _complement_clause(clause: Clause) -> Clause:
    return normalize_clause(-literal for literal in clause)


def _cycle_from_positive_full(
    formula: Formula,
    positive_full: Clause,
) -> tuple[int, ...] | None:
    n = len(variables(formula))
    negative_full = _complement_clause(positive_full)
    if negative_full not in formula:
        return None

    binary = [
        clause
        for clause in formula
        if clause not in (positive_full, negative_full)
    ]
    if len(binary) != n or any(len(clause) != 2 for clause in binary):
        return None

    positives = set(positive_full)
    edges: dict[int, int] = {}
    incoming: Counter[int] = Counter()
    for clause in binary:
        sources = [literal for literal in positives if -literal in clause]
        targets = [literal for literal in positives if literal in clause]
        if len(sources) != 1 or len(targets) != 1:
            return None
        source, target = sources[0], targets[0]
        if source == target or source in edges:
            return None
        edges[source] = target
        incoming[target] += 1

    if set(edges) != positives:
        return None
    if any(incoming[literal] != 1 for literal in positives):
        return None

    start = min(positives, key=_literal_key)
    cycle: list[int] = []
    current = start
    for _ in range(n):
        if current in cycle:
            return None
        cycle.append(current)
        current = edges[current]
    if current != start or set(cycle) != positives:
        return None
    return tuple(cycle)


def delta_two_cycle_certificate(formula: Formula) -> dict[str, object] | None:
    vars_ = variables(formula)
    n = len(vars_)
    if n < 2 or len(formula) != n + 2 or deficiency(formula) != 2:
        return None

    if n == 2:
        expected = {
            normalize_clause((sign_a * vars_[0], sign_b * vars_[1]))
            for sign_a in (-1, 1)
            for sign_b in (-1, 1)
        }
        if set(formula) != expected:
            return None
        return {
            "kind": "delta-2-cycle",
            "variable_count": 2,
            "cycle_literals": [vars_[0], vars_[1]],
            "special_case": "all-four-binary-clauses",
        }

    full_clauses = [clause for clause in formula if len(clause) == n]
    candidates: list[tuple[tuple[tuple[int, bool], ...], Clause, tuple[int, ...]]] = []
    for positive_full in full_clauses:
        cycle = _cycle_from_positive_full(formula, positive_full)
        if cycle is not None:
            candidates.append(
                (_clause_key(positive_full), positive_full, cycle)
            )
    if not candidates:
        return None

    _, positive_full, cycle = min(candidates, key=lambda item: item[0])
    return {
        "kind": "delta-2-cycle",
        "variable_count": n,
        "positive_full_clause": list(positive_full),
        "negative_full_clause": list(_complement_clause(positive_full)),
        "cycle_literals": list(cycle),
    }


def low_deficiency_normal_form(
    formula: Formula,
    expected_deficiency: int,
) -> dict[str, object] | None:
    if expected_deficiency == 1:
        if formula == ((),):
            return {
                "kind": "delta-1-empty-clause",
                "variable_count": 0,
            }
        return None
    if expected_deficiency == 2:
        return delta_two_cycle_certificate(formula)
    raise ValueError("expected_deficiency must be 1 or 2")


