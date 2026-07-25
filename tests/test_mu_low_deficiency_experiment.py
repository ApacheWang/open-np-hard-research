from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_independent_low_deficiency_experiment(tmp_path: Path) -> None:
    output = tmp_path / "results.json"
    completed = subprocess.run(
        [
            sys.executable,
            "experiments/mu-low-deficiency-v1/verify.py",
            "--max-variable",
            "3",
            "--generated-count",
            "2000",
            "--seed",
            "20260725",
            "--output",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["exhaustive_domain"]["nonempty_input_clauses"] is False
    assert report["exhaustive_domain"]["empty_clause_included"] is True
    assert report["formula_count"] == 98_161
    assert report["minimally_unsat_count"] == 539
    assert report["accepted_count"] == 539
    assert report["per_deficiency"] == {
        "1": {
            "formula_count": 17_428,
            "mu_count": 270,
            "accepted_count": 270,
        },
        "2": {
            "formula_count": 80_733,
            "mu_count": 269,
            "accepted_count": 269,
        },
    }
    assert report["mismatch_count"] == 0
    assert report["input_sha256"] == (
        "6302b6b5671e289aeb7b03274b92dda5c88bd67ff385f0374b7ad5e6de65392f"
    )
    assert report["outcome_sha256"] == (
        "b62a0ab199ae7fb32a0d2e13985b50270ec63b44c090c4b19f4285591c9eabe8"
    )
    generated = report["generated_positive_domain"]
    assert generated["case_count"] == 2000
    assert generated["accepted_count"] == 2000
    assert generated["maximum_variable_count"] == 24
    assert generated["maximum_clause_count"] == 26
    assert generated["mismatch_count"] == 0
    assert generated["sha256"] == (
        "9e75d885d24366803684440c4643cb1e88b0a3531ee2bf47f9e7d8c406f39b83"
    )
