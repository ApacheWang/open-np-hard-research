from __future__ import annotations

import copy

import pytest

from open_np_research.mu_low_deficiency import (
    normalize_formula,
    recognize_minimally_unsatisfiable_low_deficiency,
    strict_singular_dp,
    verify_low_deficiency_certificate,
)


def test_deficiency_one_pair_reduces_to_the_empty_clause() -> None:
    report = recognize_minimally_unsatisfiable_low_deficiency(((1,), (-1,)))
    assert report["accepted"] is True
    assert report["deficiency"] == 1
    assert report["singular_dp_steps"] == 1
    assert report["reduced_formula"] == [[]]
    assert report["normal_form"]["kind"] == "delta-1-empty-clause"
    assert verify_low_deficiency_certificate(report)


def test_arbitrary_size_deficiency_one_example_has_full_deletion_witnesses() -> None:
    formula = (
        (1, 2),
        (1, -2),
        (-1, 3),
        (-1, -3, 4),
        (-1, -3, -4),
    )
    report = recognize_minimally_unsatisfiable_low_deficiency(formula)
    assert report["accepted"] is True
    assert report["deficiency"] == 1
    assert report["singular_dp_steps"] == 4
    assert len(report["deletion_witnesses"]) == len(formula)
    assert verify_low_deficiency_certificate(report)


def test_binary_square_is_the_two_variable_deficiency_two_normal_form() -> None:
    formula = ((1, 2), (1, -2), (-1, 2), (-1, -2))
    report = recognize_minimally_unsatisfiable_low_deficiency(formula)
    assert report["accepted"] is True
    assert report["deficiency"] == 2
    assert report["singular_dp_steps"] == 0
    assert report["normal_form"] == {
        "kind": "delta-2-cycle",
        "variable_count": 2,
        "cycle_literals": [1, 2],
        "special_case": "all-four-binary-clauses",
    }
    assert verify_low_deficiency_certificate(report)


def test_three_variable_contradictory_cycle_is_recognized_up_to_signs() -> None:
    formula = (
        (-1, 2, -3),
        (1, -2, 3),
        (1, 2),
        (-2, -3),
        (-1, 3),
    )
    report = recognize_minimally_unsatisfiable_low_deficiency(formula)
    assert report["accepted"] is True
    assert report["deficiency"] == 2
    assert report["normal_form"]["kind"] == "delta-2-cycle"
    assert report["normal_form"]["variable_count"] == 3
    assert verify_low_deficiency_certificate(report)


def test_singular_expansion_of_a_cycle_reduces_back_to_cycle() -> None:
    formula = (
        (3, 4),
        (1, 2, -4),
        (-1, -2, -3),
        (-1, 2),
        (-2, 3),
        (-3, 1),
    )
    report = recognize_minimally_unsatisfiable_low_deficiency(formula)
    assert report["accepted"] is True
    assert report["deficiency"] == 2
    assert report["singular_dp_steps"] == 1
    assert report["normal_form"]["variable_count"] == 3
    assert verify_low_deficiency_certificate(report)


def test_nonminimal_unsatisfiable_formula_is_rejected() -> None:
    report = recognize_minimally_unsatisfiable_low_deficiency(
        ((1,), (-1,), (2,))
    )
    assert report["accepted"] is False
    assert report["reason"] == "unknown-nonsingular-normal-form"


@pytest.mark.parametrize(
    "formula, message",
    (
        (((True,),), "nonzero integers"),
        (((0,),), "nonzero integers"),
        (((1, -1),), "repeat a variable"),
        (((1,), (1,)), "duplicate clauses"),
    ),
)
def test_invalid_clause_sets_are_rejected(formula, message: str) -> None:
    report = recognize_minimally_unsatisfiable_low_deficiency(formula)
    assert report["accepted"] is False
    assert message in report["reason"]


def test_strict_sdp_rejects_tautological_resolvent() -> None:
    formula = normalize_formula(((1, 2), (-1, -2)))
    with pytest.raises(ValueError, match="tautological"):
        strict_singular_dp(formula, 1)


def test_strict_sdp_rejects_duplicate_resolvents() -> None:
    formula = normalize_formula(((1, 2), (-1, 3), (-1, 2, 3)))
    with pytest.raises(ValueError, match="duplicate resolvents"):
        strict_singular_dp(formula, 1)


def test_strict_sdp_rejects_contraction_with_untouched_clause() -> None:
    formula = normalize_formula(((1, 2), (-1, 3), (2, 3)))
    with pytest.raises(ValueError, match="existing clause"):
        strict_singular_dp(formula, 1)


def test_certificate_detects_tampering() -> None:
    report = recognize_minimally_unsatisfiable_low_deficiency(
        ((1,), (-1, 2), (-1, -2))
    )
    tampered = copy.deepcopy(report)
    tampered["trace"][0]["after_sha256"] = "0" * 64
    assert verify_low_deficiency_certificate(report)
    assert not verify_low_deficiency_certificate(tampered)
