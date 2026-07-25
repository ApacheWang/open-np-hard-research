from __future__ import annotations

import hashlib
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

    census = report["nonsingular_kernel_census"]
    assert census["artifact_sha256"] == (
        "bdb6cf51a231bc97353678bde2679fe20f32dd40f4264e7111086a2a8312b3f8"
    )
    assert census["source_sha256"] == (
        "bd39af4abd753fc06dc114125323b1a998427c2ffa3e75f91793da5cb030426b"
    )
    assert [
        (
            item["variable_count"],
            item["profile_count"],
            item["anchor_normalized_solution_count"],
            item["signed_orbit_count"],
            item["labelled_solution_count"],
        )
        for item in census["domains"]
    ] == [
        (3, 1, 7, 3, 42),
        (4, 3, 123, 10, 1_592),
        (5, 6, 215, 9, 3_790),
        (6, 11, 426, 4, 11_200),
        (7, 21, 192, 1, 8_960),
    ]
    assert census["total_signed_orbit_count"] == 27
    assert census["total_labelled_solution_count"] == 25_584
    assert census["profiles_sha256"] == (
        "68ece108a9d0772037ef744d5493e6a043986d18118be433fe904817cc487d92"
    )
    assert census["representatives_sha256"] == (
        "0450a0cc7f931111ad078919a887f882e4de6bfbb67f031ba36ae31a8b336dbb"
    )
    assert census["semantic_sha256"] == (
        "b8e3e31ac3f55533e17c01b49cd1e39785165a97ed64a0fcd5b18f6aabc4574b"
    )
    census_domains = {item["variable_count"]: item for item in census["domains"]}
    assert census_domains[3]["automorphism_order_distribution"] == {
        "2": 1,
        "4": 1,
        "8": 1,
    }
    assert census_domains[4]["automorphism_order_distribution"] == {
        "1": 1,
        "2": 5,
        "4": 2,
        "12": 1,
        "16": 1,
    }
    assert census_domains[5]["automorphism_order_distribution"] == {
        "4": 2,
        "6": 1,
        "12": 1,
        "16": 3,
        "24": 1,
        "128": 1,
    }
    assert census_domains[6]["automorphism_order_distribution"] == {
        "12": 2,
        "18": 1,
        "48": 1,
    }
    assert census_domains[7]["automorphism_order_distribution"] == {"72": 1}
    assert census["cross_checks"]["n3_orbit_stabilizer_labelled_count"]["matched"]
    assert census["cross_checks"]["n4_orbit_stabilizer_labelled_count"]["matched"]
    assert census["cross_checks"]["n7_unique_orbit_is_k2"] == {
        "matched": True,
        "orbit_count": 1,
        "automorphism_order": 72,
        "labelled_orbit_size": 8_960,
    }
    assert census["artifact_matches_replay"] is True
    assert census["mismatch_count"] == 0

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
        "40136c60b1a5f4405dfb449e6df6bd8445bc2391b5e6c2c276a011dea0e6c284"
    )


def test_recorded_uhit_delta_three_artifacts() -> None:
    root = Path("experiments/uhit-delta-three-v1")
    expected = json.loads((root / "expected-values.json").read_text(encoding="utf-8"))
    recorded = json.loads((root / "results.json").read_text(encoding="utf-8"))

    assert recorded["semantic_sha256"] == expected["semantic_sha256"]
    assert recorded["mismatch_count"] == expected["mismatch_count"] == 0
    assert hashlib.sha256((root / "results.json").read_bytes()).hexdigest() == (
        expected["recorded_results_sha256"]
    )

    census_expected = expected["nonsingular_kernel_census"]
    census_recorded = recorded["nonsingular_kernel_census"]
    assert census_recorded["artifact_sha256"] == census_expected[
        "recorded_artifact_sha256"
    ]
    assert census_recorded["source_sha256"] == census_expected["source_sha256"]
    assert census_recorded["profiles_sha256"] == census_expected["profiles_sha256"]
    assert census_recorded["representatives_sha256"] == census_expected[
        "representatives_sha256"
    ]
    assert census_recorded["semantic_sha256"] == census_expected["semantic_sha256"]
    assert census_recorded["artifact_matches_replay"] is True

    for line in (root / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        assert hashlib.sha256((root / relative).read_bytes()).hexdigest() == digest
