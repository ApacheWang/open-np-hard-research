"""Certified low-deficiency minimal-unsatisfiability normal forms.

The certificate is sound by direct verification of strict singular
Davis--Putnam steps and reconstructed clause-deletion witnesses. Completeness
for deficiency one and two is an attributed literature result documented in
``foundations/minimal-unsat-low-deficiency.md`` and tracked by issue #7.
"""

from __future__ import annotations

from typing import Iterable, Mapping

from .mu_low_deficiency_core import (
    Formula,
    SingularDPStep,
    _clause_key,
    _formula_data,
    _formula_sha256,
    deficiency,
    normalize_formula,
    singular_literals,
    strict_singular_dp,
    variables,
)
from .mu_low_deficiency_normal_forms import low_deficiency_normal_form
from .mu_low_deficiency_witnesses import (
    _base_deletion_witnesses,
    _reverse_step_witnesses,
    _verify_deletion_witnesses,
)

def recognize_minimally_unsatisfiable_low_deficiency(
    raw_formula: Iterable[Iterable[int]],
    *,
    include_deletion_witnesses: bool = True,
) -> dict[str, object]:
    try:
        original = normalize_formula(raw_formula)
    except ValueError as error:
        return {
            "accepted": False,
            "reason": f"invalid-formula: {error}",
        }

    delta = deficiency(original)
    if delta not in (1, 2):
        return {
            "accepted": False,
            "reason": "deficiency-not-supported",
            "deficiency": delta,
            "formula": _formula_data(original),
        }

    current = original
    trace: list[SingularDPStep] = []
    while variables(current):
        candidates = singular_literals(current)
        if not candidates:
            break
        try:
            current, step = strict_singular_dp(current, candidates[0])
        except ValueError as error:
            return {
                "accepted": False,
                "reason": f"invalid-singular-step: {error}",
                "deficiency": delta,
                "formula": _formula_data(original),
                "reduced_formula": _formula_data(current),
                "trace": [item.data() for item in trace],
            }
        trace.append(step)

    normal_form = low_deficiency_normal_form(current, delta)
    if normal_form is None:
        return {
            "accepted": False,
            "reason": "unknown-nonsingular-normal-form",
            "deficiency": delta,
            "formula": _formula_data(original),
            "reduced_formula": _formula_data(current),
            "trace": [item.data() for item in trace],
        }

    report: dict[str, object] = {
        "schema_version": 1,
        "certificate_type": "mu-low-deficiency-sdp-v1",
        "accepted": True,
        "reason": None,
        "deficiency": delta,
        "formula": _formula_data(original),
        "formula_sha256": _formula_sha256(original),
        "reduced_formula": _formula_data(current),
        "reduced_formula_sha256": _formula_sha256(current),
        "normal_form": normal_form,
        "singular_dp_steps": len(trace),
        "trace": [item.data() for item in trace],
    }

    if include_deletion_witnesses:
        witnesses = _base_deletion_witnesses(current, normal_form)
        before_formulas: list[Formula] = [original]
        replay = original
        for step in trace:
            replay, _ = strict_singular_dp(replay, step.main_literal)
            before_formulas.append(replay)
        if replay != current:
            raise AssertionError("internal trace replay failed")
        for index in range(len(trace) - 1, -1, -1):
            witnesses = _reverse_step_witnesses(
                before_formulas[index],
                witnesses,
                trace[index],
            )
        _verify_deletion_witnesses(original, witnesses)
        report["deletion_witnesses"] = [
            {
                "removed_clause": list(clause),
                "assignment": {
                    str(variable): value
                    for variable, value in sorted(assignment.items())
                },
            }
            for clause, assignment in sorted(
                witnesses.items(),
                key=lambda item: _clause_key(item[0]),
            )
        ]

    return report


def verify_low_deficiency_certificate(report: Mapping[str, object]) -> bool:
    try:
        if report.get("schema_version") != 1:
            return False
        if report.get("certificate_type") != "mu-low-deficiency-sdp-v1":
            return False
        if report.get("accepted") is not True:
            return False
        formula = normalize_formula(report["formula"])
        recomputed = recognize_minimally_unsatisfiable_low_deficiency(
            formula,
            include_deletion_witnesses="deletion_witnesses" in report,
        )
        return recomputed == dict(report)
    except (KeyError, TypeError, ValueError):
        return False
