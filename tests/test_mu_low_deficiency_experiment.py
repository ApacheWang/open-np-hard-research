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
    assert report["formula_count"] == 80_733
    assert report["minimally_unsat_count"] == 538
    assert report["accepted_count"] == 538
    assert report["per_deficiency"] == {
        "1": {
            "formula_count": 14_911,
            "mu_count": 269,
            "accepted_count": 269,
        },
        "2": {
            "formula_count": 65_822,
            "mu_count": 269,
            "accepted_count": 269,
        },
    }
    assert report["mismatch_count"] == 0
    assert report["input_sha256"] == (
        "d0b96486b8267cd369a1fd481897fc0db7b219304b65aff9616c904739f57e2b"
    )
    assert report["outcome_sha256"] == (
        "dec1812dc8fa0a197286974be739f17d6455bd212a6529d055b21ea21d8942f3"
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
