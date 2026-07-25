"""Independent UHIT deficiency-three representation and certificate checks.

This module uses only the Python standard library and imports no project code.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from fractions import Fraction
from itertools import combinations
from typing import Iterable, Mapping

Literal = int
Clause = frozenset[Literal]
Formula = frozenset[Clause]
Assignment = dict[int, bool]


def literal_key(literal: int) -> tuple[int, bool]:
    return (abs(literal), literal < 0)


def canonical_clause(clause: Clause) -> list[int]:
    return sorted(clause, key=literal_key)


def canonical_formula(formula: Formula) -> list[list[int]]:
    return sorted(
        (canonical_clause(clause) for clause in formula),
        key=lambda clause: tuple(literal_key(literal) for literal in clause),
    )


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def formula_sha256(formula: Formula) -> str:
    return hashlib.sha256(canonical_json(canonical_formula(formula)).encode("utf-8")).hexdigest()


def normalize_formula(raw_formula: Iterable[Iterable[int]]) -> Formula:
    clauses: list[Clause] = []
    for raw_clause in raw_formula:
        literals = tuple(raw_clause)
        if any(type(literal) is not int or literal == 0 for literal in literals):
            raise ValueError("literals must be nonzero integers other than bool")
        if len({abs(literal) for literal in literals}) != len(literals):
            raise ValueError("a clause may not repeat a variable or contain a tautology")
        clauses.append(frozenset(literals))
    if len(set(clauses)) != len(clauses):
        raise ValueError("duplicate clauses are not allowed")
    return frozenset(clauses)


def variables(formula: Formula) -> tuple[int, ...]:
    return tuple(sorted({abs(literal) for clause in formula for literal in clause}))


def deficiency(formula: Formula) -> int:
    return len(formula) - len(variables(formula))


def is_hitting(formula: Formula) -> bool:
    return all(any(-literal in right for literal in left) for left, right in combinations(formula, 2))


def dyadic_weight(formula: Formula) -> Fraction:
    return sum((Fraction(1, 1 << len(clause)) for clause in formula), Fraction())


def fraction_data(value: Fraction) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


def literal_true(literal: int, assignment: Mapping[int, bool]) -> bool:
    return assignment.get(abs(literal)) == (literal > 0)


def clause_satisfied(clause: Clause, assignment: Mapping[int, bool]) -> bool:
    return any(literal_true(literal, assignment) for literal in clause)


def formula_satisfied(formula: Formula, assignment: Mapping[int, bool]) -> bool:
    return all(clause_satisfied(clause, assignment) for clause in formula)


def deletion_witness(formula: Formula, removed: Clause) -> Assignment:
    assignment: Assignment = {variable: False for variable in variables(formula)}
    for literal in removed:
        assignment[abs(literal)] = literal < 0
    remaining = frozenset(clause for clause in formula if clause != removed)
    if clause_satisfied(removed, assignment) or not formula_satisfied(remaining, assignment):
        raise AssertionError("independent deletion witness construction failed")
    return assignment


def all_deletion_witnesses_valid(formula: Formula) -> bool:
    try:
        for clause in formula:
            deletion_witness(formula, clause)
        return True
    except AssertionError:
        return False


def literal_counts(formula: Formula) -> Counter[int]:
    return Counter(literal for clause in formula for literal in clause)


def singular_literals(formula: Formula) -> tuple[int, ...]:
    counts = literal_counts(formula)
    return tuple(
        sorted(
            (literal for literal, count in counts.items() if count == 1 and counts[-literal] >= 1),
            key=literal_key,
        )
    )


def strict_sdp(formula: Formula, main_literal: int) -> tuple[Formula, dict[str, object]]:
    counts = literal_counts(formula)
    if counts[main_literal] != 1 or counts[-main_literal] < 1:
        raise ValueError("selected literal is not singular")
    main = next(clause for clause in formula if main_literal in clause)
    sides = tuple(sorted((clause for clause in formula if -main_literal in clause), key=lambda c: tuple(canonical_clause(c))))
    untouched = frozenset(clause for clause in formula if main_literal not in clause and -main_literal not in clause)
    prefix = set(main) - {main_literal}
    resolvents: list[Clause] = []
    for side in sides:
        merged = prefix | (set(side) - {-main_literal})
        if any(-literal in merged for literal in merged):
            raise ValueError("tautological resolvent")
        resolvents.append(frozenset(merged))
    if len(set(resolvents)) != len(resolvents):
        raise ValueError("duplicate-resolvent contraction")
    if set(resolvents) & set(untouched):
        raise ValueError("existing-clause contraction")
    after = frozenset(set(untouched) | set(resolvents))
    if len(after) != len(formula) - 1:
        raise ValueError("clause count did not decrease by one")
    if len(variables(after)) != len(variables(formula)) - 1:
        raise ValueError("variable count did not decrease by one")
    if deficiency(after) != deficiency(formula):
        raise ValueError("deficiency changed")
    record = {
        "main_literal": main_literal,
        "main_clause": canonical_clause(main),
        "side_clauses": [canonical_clause(clause) for clause in sides],
        "resolvents": [canonical_clause(clause) for clause in resolvents],
        "before_sha256": formula_sha256(formula),
        "after_sha256": formula_sha256(after),
        "before_clause_count": len(formula),
        "after_clause_count": len(after),
        "before_variable_count": len(variables(formula)),
        "after_variable_count": len(variables(after)),
        "deficiency": deficiency(formula),
        "before_hitting": is_hitting(formula),
        "after_hitting": is_hitting(after),
        "before_weight": fraction_data(dyadic_weight(formula)),
        "after_weight": fraction_data(dyadic_weight(after)),
    }
    return after, record


def independent_certificate(formula: Formula, *, reduction_order: str = "first") -> dict[str, object]:
    if reduction_order not in ("first", "last"):
        raise ValueError("reduction_order must be first or last")
    if deficiency(formula) != 3:
        return {"accepted": False, "reason": "deficiency-not-three"}
    if not is_hitting(formula):
        return {"accepted": False, "reason": "not-hitting"}
    if dyadic_weight(formula) != 1:
        return {"accepted": False, "reason": "hitting-weight-not-one"}

    current = formula
    trace: list[dict[str, object]] = []
    while True:
        candidates = singular_literals(current)
        if not candidates:
            break
        selected = candidates[0] if reduction_order == "first" else candidates[-1]
        try:
            current, record = strict_sdp(current, selected)
        except ValueError as error:
            return {"accepted": False, "reason": f"invalid-singular-step: {error}", "trace": trace}
        if not is_hitting(current) or dyadic_weight(current) != 1:
            return {"accepted": False, "reason": "singular-step-invariant-failure", "trace": [*trace, record]}
        trace.append(record)

    n = len(variables(current))
    c = len(current)
    if n > 7 or c > 10:
        return {
            "accepted": False,
            "reason": "kernel-bound-exceeded",
            "terminal_variable_count": n,
            "terminal_clause_count": c,
            "trace": trace,
        }
    return {
        "schema_version": 1,
        "certificate_type": "independent-uhit-delta-three-v1",
        "accepted": True,
        "reason": None,
        "reduction_order": reduction_order,
        "formula": canonical_formula(formula),
        "formula_sha256": formula_sha256(formula),
        "trace": trace,
        "kernel": {
            "formula": canonical_formula(current),
            "formula_sha256": formula_sha256(current),
            "variable_count": n,
            "clause_count": c,
            "nonsingular": not singular_literals(current),
        },
        "deletion_witnesses_valid": all_deletion_witnesses_valid(formula),
    }


def verify_independent_certificate(report: Mapping[str, object]) -> bool:
    try:
        if report.get("schema_version") != 1 or report.get("accepted") is not True:
            return False
        formula = normalize_formula(report["formula"])  # type: ignore[arg-type]
        order = str(report["reduction_order"])
        return independent_certificate(formula, reduction_order=order) == dict(report)
    except (KeyError, TypeError, ValueError):
        return False


def f3(offset: int = 0) -> Formula:
    a, b, c = offset + 1, offset + 2, offset + 3
    return normalize_formula(
        [
            [a, b, c],
            [-a, -b, -c],
            [-a, b],
            [-b, c],
            [-c, a],
        ]
    )


def tight_k2() -> Formula:
    left = [set(clause) | {7} for clause in f3(0)]
    right = [set(clause) | {-7} for clause in f3(3)]
    return normalize_formula([*left, *right])


def split_clause(formula: Formula, clause: Clause, variable: int) -> Formula:
    if variable in variables(formula) or -variable in {literal for c in formula for literal in c}:
        raise ValueError("split variable must be fresh")
    if clause not in formula:
        raise ValueError("split clause is not in the formula")
    return frozenset(
        {
            *(candidate for candidate in formula if candidate != clause),
            frozenset(set(clause) | {variable}),
            frozenset(set(clause) | {-variable}),
        }
    )
