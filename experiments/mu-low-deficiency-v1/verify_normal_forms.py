"""Independent low-deficiency normal-form classifier."""

from __future__ import annotations

from collections import Counter

from verify_common import (
    Formula,
    canonical_formula,
    deficiency,
    independent_sdp,
    literal_counts,
    variables,
)

def delta_two_cycle(formula: Formula) -> tuple[bool, list[int] | None]:
    vars_ = variables(formula)
    n = len(vars_)
    if n < 2 or len(formula) != n + 2:
        return False, None
    if n == 2:
        expected = {
            frozenset((sa * vars_[0], sb * vars_[1]))
            for sa in (-1, 1)
            for sb in (-1, 1)
        }
        return (formula == frozenset(expected), list(vars_) if formula == frozenset(expected) else None)

    for positive in (clause for clause in formula if len(clause) == n):
        negative = frozenset(-literal for literal in positive)
        if negative not in formula:
            continue
        edges: dict[int, int] = {}
        indegree: Counter[int] = Counter()
        good = True
        for clause in formula - {positive, negative}:
            if len(clause) != 2:
                good = False
                break
            source = [literal for literal in positive if -literal in clause]
            target = [literal for literal in positive if literal in clause]
            if len(source) != 1 or len(target) != 1 or source[0] == target[0] or source[0] in edges:
                good = False
                break
            edges[source[0]] = target[0]
            indegree[target[0]] += 1
        if not good or set(edges) != set(positive) or any(indegree[x] != 1 for x in positive):
            continue
        start = min(positive, key=lambda literal: (abs(literal), literal < 0))
        cycle: list[int] = []
        current = start
        for _ in range(n):
            if current in cycle:
                good = False
                break
            cycle.append(current)
            current = edges[current]
        if good and current == start and set(cycle) == set(positive):
            return True, cycle
    return False, None


def independent_classifier(formula: Formula) -> dict[str, object]:
    delta = deficiency(formula)
    if delta not in (1, 2):
        return {"accepted": False, "reason": "unsupported-deficiency"}
    current = formula
    steps = 0
    while variables(current):
        counts = literal_counts(current)
        candidates = sorted(
            (
                literal
                for literal, count in counts.items()
                if count == 1 and counts[-literal] > 0
            ),
            key=lambda literal: (abs(literal), literal < 0),
        )
        if not candidates:
            break
        next_formula = independent_sdp(current, candidates[0])
        if next_formula is None:
            return {"accepted": False, "reason": "non-strict-sdp", "steps": steps}
        current = next_formula
        steps += 1
    if delta == 1:
        accepted = current == frozenset({frozenset()})
        return {
            "accepted": accepted,
            "reason": None if accepted else "wrong-delta-one-normal-form",
            "normal_form": "empty-clause" if accepted else canonical_formula(current),
            "steps": steps,
        }
    accepted, cycle = delta_two_cycle(current)
    return {
        "accepted": accepted,
        "reason": None if accepted else "wrong-delta-two-normal-form",
        "normal_form": "contradictory-cycle" if accepted else canonical_formula(current),
        "cycle": cycle,
        "steps": steps,
    }


