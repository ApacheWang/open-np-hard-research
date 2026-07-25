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
        / "three-clause-classification-v1"
        / "verify.py"
    )
    specification = importlib.util.spec_from_file_location(
        "three_clause_independent_verifier",
        path,
    )
    assert specification is not None
    assert specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def test_independent_verifier_recovers_the_recorded_domain(
    verifier: ModuleType,
) -> None:
    report = verifier.run(3, ["python", "verify.py"])

    assert report["formula_count"] == 3050
    assert report["sat_count"] == 2928
    assert report["unsat_count"] == 122
    assert report["classification_counts"] == {
        "complementary-unit-pair": 90,
        "two-units-and-binary": 16,
        "one-unit-and-two-binaries": 16,
    }
    assert report["mismatch_count"] == 0
    assert report["input_sha256"] == (
        "9a39e2ba61822e29dc1b79a9ec206379e"
        "084ac271dd0f7df15c84f5e57a3c9a0"
    )
    assert report["outcome_sha256"] == (
        "10f43ed246a793bf495b984d430df807"
        "1cdc6aa2b9d2e64401a63c59de28cb3a"
    )


def test_independent_verifier_preserves_a_complete_counterexample(
    verifier: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(verifier, "structural_witness", lambda formula: None)
    report = verifier.run(1, ["python", "verify.py"])

    assert report["mismatch_count"] == 2
    mismatch = next(
        item
        for item in report["mismatches"]
        if item["reason"] == "status disagreement"
    )
    assert mismatch["reason"] == "status disagreement"
    assert mismatch["declared_variable_count"] == 1
    assert mismatch["formula"] == [[-1], [1]]
    assert mismatch["oracle"] == {"status": "unsat", "model": None}
    assert mismatch["classification"] is None
