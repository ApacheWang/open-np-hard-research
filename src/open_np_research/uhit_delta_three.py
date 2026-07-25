"""Certificates for unsatisfiable hitting clause-sets of deficiency three.

Soundness is checked directly: the input is hitting, has exact dyadic weight one,
and every accepted singular Davis--Putnam step preserves the representation,
hitting property, weight, and deficiency.  The terminal seven-variable bound is
a literature-backed completeness dependency documented in
``foundations/uhit-deficiency-three.md``.
"""
from __future__ import annotations

from fractions import Fraction
from itertools import combinations
from typing import Iterable, Mapping

from .mu_low_deficiency_core import (
    Assignment,
    Clause,
    Formula,
    _clause_key,
    _formula_data,
    _formula_sha256,
    deficiency,
    normalize_formula,
    satisfies,
    satisfies_clause,
    singular_literals,
    strict_singular_dp,
    variables,
)

CERTIFICATE_TYPE = "uhit-delta-three-sdp-v1"
KERNEL_VARIABLE_BOUND = 7
KERNEL_CLAUSE_BOUND = 10


def is_hitting(formula: Formula) -> bool:
    """Return whether every pair of clauses contains complementary literals."""
    for left, right in combinations(formula, 2):
        if not any(-literal in right for literal in left):
            return False
    return True


def dyadic_weight(formula: Formula) -> Fraction:
    """Return ``sum(2**(-len(C)) for C in formula)`` exactly."""
    return sum((Fraction(1, 1 << len(clause)) for clause in formula), Fraction())


def _fraction_data(value: Fraction) -> dict[str, int]:
    return {"numerator": value.numerator, "denominator": value.denominator}


def _deletion_witness(formula: Formula, removed: Clause) -> Assignment:
    """Construct a model of ``formula - {removed}`` by falsifying ``removed``.

    Hitting guarantees that every other clause contains the complement of a
    literal from ``removed`` and is therefore satisfied by this assignment.
    Variables not occurring in ``removed`` are deterministically set to false.
    """
    assignment: Assignment = {variable: False for variable in variables(formula)}
    for literal in removed:
        assignment[abs(literal)] = literal < 0
    remaining = tuple(clause for clause in formula if clause != removed)
    if satisfies_clause(removed, assignment):
        raise ValueError("deletion witness does not falsify the removed clause")
    if not satisfies(remaining, assignment):
        raise ValueError("deletion witness does not satisfy the remaining formula")
    return assignment


def _deletion_witness_data(formula: Formula) -> list[dict[str, object]]:
    return [
        {
            "removed_clause": list(clause),
            "assignment": {
                str(variable): value
                for variable, value in sorted(_deletion_witness(formula, clause).items())
            },
        }
        for clause in sorted(formula, key=_clause_key)
    ]


def _step_data(before: Formula, after: Formula, step: object) -> dict[str, object]:
    data = step.data()  # type: ignore[attr-defined]
    data.update(
        {
            "before_hitting": is_hitting(before),
            "after_hitting": is_hitting(after),
            "before_weight": _fraction_data(dyadic_weight(before)),
            "after_weight": _fraction_data(dyadic_weight(after)),
        }
    )
    return data


def certify_uhit_deficiency_three(
    raw_formula: Iterable[Iterable[int]],
    *,
    include_deletion_witnesses: bool = True,
) -> dict[str, object]:
    """Return a deterministic certificate for the promised ``UHIT_delta=3`` class.

    Rejection is deliberately inconclusive outside the promised class.  It does
    not decide unrestricted SAT or all minimally unsatisfiable formulas of
    deficiency three.
    """
    try:
        original = normalize_formula(raw_formula)
    except (TypeError, ValueError) as error:
        return {"accepted": False, "reason": f"invalid-formula: {error}"}

    delta = deficiency(original)
    if delta != 3:
        return {
            "accepted": False,
            "reason": "deficiency-not-three",
            "deficiency": delta,
            "formula": _formula_data(original),
        }
    if not is_hitting(original):
        return {
            "accepted": False,
            "reason": "not-hitting",
            "deficiency": delta,
            "formula": _formula_data(original),
        }
    weight = dyadic_weight(original)
    if weight != 1:
        return {
            "accepted": False,
            "reason": "hitting-weight-not-one",
            "deficiency": delta,
            "weight": _fraction_data(weight),
            "formula": _formula_data(original),
        }

    current = original
    trace: list[dict[str, object]] = []
    while True:
        candidates = singular_literals(current)
        if not candidates:
            break
        selected = candidates[0]
        before = current
        try:
            current, step = strict_singular_dp(current, selected)
        except ValueError as error:
            return {
                "accepted": False,
                "reason": f"invalid-singular-step: {error}",
                "deficiency": delta,
                "formula": _formula_data(original),
                "reduced_formula": _formula_data(current),
                "trace": trace,
            }
        if not is_hitting(current):
            return {
                "accepted": False,
                "reason": "singular-step-lost-hitting",
                "deficiency": delta,
                "formula": _formula_data(original),
                "reduced_formula": _formula_data(current),
                "trace": [*trace, _step_data(before, current, step)],
            }
        if dyadic_weight(current) != 1:
            return {
                "accepted": False,
                "reason": "singular-step-changed-weight",
                "deficiency": delta,
                "formula": _formula_data(original),
                "reduced_formula": _formula_data(current),
                "trace": [*trace, _step_data(before, current, step)],
            }
        trace.append(_step_data(before, current, step))

    terminal_variables = len(variables(current))
    terminal_clauses = len(current)
    if singular_literals(current):
        raise AssertionError("internal reduction stopped at a singular formula")
    if terminal_variables > KERNEL_VARIABLE_BOUND or terminal_clauses > KERNEL_CLAUSE_BOUND:
        return {
            "accepted": False,
            "reason": "literature-kernel-bound-exceeded",
            "deficiency": delta,
            "formula": _formula_data(original),
            "reduced_formula": _formula_data(current),
            "terminal_variable_count": terminal_variables,
            "terminal_clause_count": terminal_clauses,
            "trace": trace,
        }

    report: dict[str, object] = {
        "schema_version": 1,
        "certificate_type": CERTIFICATE_TYPE,
        "accepted": True,
        "reason": None,
        "deficiency": delta,
        "hitting": True,
        "weight": _fraction_data(weight),
        "formula": _formula_data(original),
        "formula_sha256": _formula_sha256(original),
        "singular_dp_steps": len(trace),
        "trace": trace,
        "kernel": {
            "formula": _formula_data(current),
            "formula_sha256": _formula_sha256(current),
            "variable_count": terminal_variables,
            "clause_count": terminal_clauses,
            "deficiency": deficiency(current),
            "hitting": is_hitting(current),
            "weight": _fraction_data(dyadic_weight(current)),
            "nonsingular": not singular_literals(current),
            "variable_bound": KERNEL_VARIABLE_BOUND,
            "clause_bound": KERNEL_CLAUSE_BOUND,
        },
        "scope": (
            "Certificate for unsatisfiable hitting clause-sets of deficiency three; "
            "the seven-variable terminal bound is literature-backed and this does "
            "not decide unrestricted SAT."
        ),
    }
    if include_deletion_witnesses:
        report["deletion_witnesses"] = _deletion_witness_data(original)
    return report


def verify_uhit_deficiency_three_certificate(report: Mapping[str, object]) -> bool:
    """Detect any change to a certificate by deterministic full recomputation."""
    try:
        if report.get("schema_version") != 1:
            return False
        if report.get("certificate_type") != CERTIFICATE_TYPE:
            return False
        if report.get("accepted") is not True:
            return False
        formula = normalize_formula(report["formula"])  # type: ignore[arg-type]
        recomputed = certify_uhit_deficiency_three(
            formula,
            include_deletion_witnesses="deletion_witnesses" in report,
        )
        return recomputed == dict(report)
    except (KeyError, TypeError, ValueError):
        return False
