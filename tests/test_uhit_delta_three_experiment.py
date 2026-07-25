from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_independent_uhit_delta_three_experiment(tmp_path: Path) -> None:
    output = tmp_path / "results.json"
    completed = subprocess.run(
        [
            sys.executable,
            "experiments/uhit-delta-three-v1/verify.py",
            "--max-variable",
            "4",
            "--generated-count",
            "1000",
            "--seed",
            "20260725",
            "--max-extensions",
            "24",
            "--output",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    domains = {str(item["variable_count"]): item for item in report["labelled_exact_cover_domains"]}

    assert domains["3"]["labelled_count"] == 42
    assert domains["3"]["nonsingular_count"] == 42
    assert domains["3"]["signed_orbit_count"] == 3
    assert domains["3"]["input_sha256"] == (
        "a119b317cfa6d5c98bfdfb6b0d61c4d101aa394ea7c987a9366000f3f66e3a89"
    )
    assert domains["3"]["outcome_sha256"] == (
        "e8c332a7f7156395c1a6c3e3b62aaea14bd1a7089f540b955eb69a5531268d44"
    )
    assert domains["3"]["representatives_sha256"] == (
        "9284ac3253804c19650144ae5d3ad897ff2336dfea68292a4ac026e4bd499a19"
    )

    assert domains["4"]["labelled_count"] == 4952
    assert domains["4"]["nonsingular_count"] == 1592
    assert domains["4"]["signed_orbit_count"] == 10
    assert domains["4"]["input_sha256"] == (
        "1f386891f9b3281999f4d791ee7d5b11ea6ae09beb894d08761aae2c8e4f1d4e"
    )
    assert domains["4"]["outcome_sha256"] == (
        "a99d94ef3943072fabd3f2a2345baa43362dd01816dcda42ae171d45beb89542"
    )
    assert domains["4"]["representatives_sha256"] == (
        "ea7beca760766f224d5e3d06d502fd976177c2bfb644c5419b4a8d03f1fd18d8"
    )

    generated = report["generated_positive_domain"]
    assert generated["case_count"] == 1000
    assert generated["maximum_variable_count"] == 31
    assert generated["maximum_clause_count"] == 34
    assert generated["tight_kernel_sha256"] == (
        "ab58e2421c81589201394dc7a031d72ffbc386a0913e68a465e09da2c89c2db1"
    )
    assert generated["sha256"] == (
        "1a7e52b51492a0271a28653b12d090f2e2667623b62897befd2b7d4517b8e9af"
    )
    assert generated["mismatch_count"] == 0

    negatives = report["negative_cases"]
    assert negatives["case_count"] == 7
    assert negatives["passed_count"] == 7
    assert negatives["failure_count"] == 0
    assert negatives["sha256"] == (
        "01b4bbf09b3bf7b7e8ec85fcbd06d8b866fb4979a5e7a1ebeeb45c366a24209f"
    )
    assert report["mismatch_count"] == 0
    assert report["semantic_sha256"] == (
        "6ff973d7a5df7884756ef3e8c398bf2a031e1f7801f9a7b526f235b2e235f5b3"
    )
