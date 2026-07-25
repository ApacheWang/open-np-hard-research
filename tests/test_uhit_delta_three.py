from __future__ import annotations

import copy

from open_np_research.uhit_delta_three import (
    certify_uhit_deficiency_three,
    dyadic_weight,
    is_hitting,
    verify_uhit_deficiency_three_certificate,
)


def f3(offset: int = 0) -> list[list[int]]:
    a, b, c = offset + 1, offset + 2, offset + 3
    return [
        [a, b, c],
        [-a, -b, -c],
        [-a, b],
        [-b, c],
        [-c, a],
    ]


def k2() -> list[list[int]]:
    return [
        [*clause, 7] for clause in f3(0)
    ] + [
        [*clause, -7] for clause in f3(3)
    ]


def split_clause(formula: list[list[int]], index: int, variable: int) -> list[list[int]]:
    selected = formula[index]
    return [
        *formula[:index],
        [*selected, variable],
        [*selected, -variable],
        *formula[index + 1 :],
    ]


def test_tight_k2_kernel_is_certified() -> None:
    formula = k2()
    report = certify_uhit_deficiency_three(formula)
    assert report["accepted"] is True
    assert report["singular_dp_steps"] == 0
    assert report["kernel"]["variable_count"] == 7
    assert report["kernel"]["clause_count"] == 10
    assert report["kernel"]["nonsingular"] is True
    assert len(report["deletion_witnesses"]) == 10
    assert verify_uhit_deficiency_three_certificate(report)


def test_repeated_singular_extensions_reduce_to_k2() -> None:
    formula = k2()
    for variable in range(8, 25):
        formula = split_clause(formula, (variable * 7) % len(formula), variable)
    report = certify_uhit_deficiency_three(formula)
    assert report["accepted"] is True
    assert report["singular_dp_steps"] == 17
    assert report["kernel"]["variable_count"] == 7
    assert report["kernel"]["clause_count"] == 10
    assert len(report["deletion_witnesses"]) == len(formula)
    assert verify_uhit_deficiency_three_certificate(report)


def test_promised_class_checks_are_distinct() -> None:
    wrong_deficiency = k2()[:-1]
    report = certify_uhit_deficiency_three(wrong_deficiency)
    assert report["accepted"] is False
    assert report["reason"] == "deficiency-not-three"

    non_hitting = [[1], [-1], [2], [-2], [3], [-3]]
    report = certify_uhit_deficiency_three(non_hitting)
    assert report["accepted"] is False
    assert report["reason"] == "not-hitting"

    # Six distinct full clauses over three variables are pairwise hitting but
    # cover only six of the eight assignments.
    incomplete_cover = [
        [1, 2, 3],
        [1, 2, -3],
        [1, -2, 3],
        [1, -2, -3],
        [-1, 2, 3],
        [-1, 2, -3],
    ]
    report = certify_uhit_deficiency_three(incomplete_cover)
    assert report["accepted"] is False
    assert report["reason"] == "hitting-weight-not-one"


def test_exact_hitting_weight_helpers() -> None:
    from open_np_research.mu_low_deficiency_core import normalize_formula

    formula = normalize_formula(k2())
    assert is_hitting(formula)
    assert dyadic_weight(formula) == 1


def test_certificate_tampering_is_detected() -> None:
    report = certify_uhit_deficiency_three(split_clause(k2(), 0, 8))
    assert verify_uhit_deficiency_three_certificate(report)

    changed_hash = copy.deepcopy(report)
    changed_hash["trace"][0]["after_sha256"] = "0" * 64
    assert not verify_uhit_deficiency_three_certificate(changed_hash)

    changed_kernel = copy.deepcopy(report)
    changed_kernel["kernel"]["variable_count"] = 6
    assert not verify_uhit_deficiency_three_certificate(changed_kernel)

    changed_witness = copy.deepcopy(report)
    first_assignment = changed_witness["deletion_witnesses"][0]["assignment"]
    key = next(iter(first_assignment))
    first_assignment[key] = not first_assignment[key]
    assert not verify_uhit_deficiency_three_certificate(changed_witness)


def test_certificate_without_deletion_witnesses() -> None:
    report = certify_uhit_deficiency_three(k2(), include_deletion_witnesses=False)
    assert "deletion_witnesses" not in report
    assert verify_uhit_deficiency_three_certificate(report)


def test_deterministic_generated_project_corpus() -> None:
    import random

    rng = random.Random(20260725)
    for _ in range(64):
        formula = k2()
        extension_count = 1 + rng.randrange(12)
        for variable in range(8, 8 + extension_count):
            formula = split_clause(formula, rng.randrange(len(formula)), variable)
        report = certify_uhit_deficiency_three(formula)
        assert report["accepted"] is True
        assert report["singular_dp_steps"] == extension_count
        assert report["kernel"]["variable_count"] == 7
        assert report["kernel"]["clause_count"] == 10
        assert verify_uhit_deficiency_three_certificate(report)
