from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest


@pytest.fixture(scope="module")
def verifier() -> ModuleType:
    path = (
        Path(__file__).parents[1]
        / "experiments"
        / "four-clause-classification-v1"
        / "verify.py"
    )
    specification = importlib.util.spec_from_file_location(
        "four_clause_independent_verifier",
        path,
    )
    assert specification is not None
    assert specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def test_independent_verifier_recovers_the_three_variable_certificate(
    verifier: ModuleType,
) -> None:
    report = verifier.run(3, ["python", "verify.py"])

    assert report["formula_count"] == 18070
    assert report["sat_count"] == 16336
    assert report["unsat_count"] == 1734
    assert report["classification_counts"] == {
        "complementary-unit-pair": 944,
        "two-units-and-binary": 280,
        "one-unit-and-two-binaries": 264,
        "unit-lift": 236,
        "binary-square": 4,
        "binary-cycle": 6,
    }
    certificate = report["minimal_four_clause_certificate"]
    assert certificate["labelled_core_count"] == 245
    assert certificate["signed_permutation_orbit_count"] == 11
    assert certificate["representatives_sha256"] == (
        "7d1c531d91085bd65c080297882aafcaa"
        "b935c2841fd5e652e63be5f87afbcbd"
    )
    assert report["mismatch_count"] == 0
    assert report["input_sha256"] == (
        "3b8ddc227505f35b4845904aec649ed0"
        "59731e60066e4d885043c0e503b78a2d"
    )
    assert report["outcome_sha256"] == (
        "80bfdc4fe30a40e55425f88ea5c1111"
        "c25ba748e569db4ae4b55fc5982505fb4"
    )


def test_independent_verifier_preserves_a_complete_counterexample(
    verifier: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(verifier, "structural_witness", lambda formula: None)
    report = verifier.run(1, ["python", "verify.py"])

    assert report["mismatch_count"] == 1
    mismatch = report["mismatches"][0]
    assert mismatch["reason"] == "status disagreement"
    assert mismatch["declared_variable_count"] == 1
    assert mismatch["formula"] == [[-1], [1]]
    assert mismatch["oracle"] == {"status": "unsat", "model": None}
    assert mismatch["classification"] is None
