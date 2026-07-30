from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path


EXPERIMENT = Path(__file__).resolve().parents[1]
FULL_SHA256 = "01868e2ef50e71952ab0de3089256445dd5019bd0e4a55df78b16da2707b1e73"


def load_script(name: str):
    path = EXPERIMENT / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"erdos475_p31_{name}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_burnside_counts_and_full_boundary() -> None:
    verifier = load_script("verify")
    expected = [
        1,
        1,
        15,
        136,
        917,
        4751,
        19811,
        67860,
        195143,
        476913,
        1001603,
        1820910,
        2883289,
        3991995,
        4847637,
        5170604,
    ]
    assert [verifier.burnside_orbit_count(31, r) for r in range(16)] == expected
    assert verifier.expected_domain_orbits(15) == 35_792_567
    assert verifier.FULL_SHA256 == FULL_SHA256


def test_generator_and_verifier_pin_the_same_full_digest() -> None:
    generator = load_script("generate")
    verifier = load_script("verify")
    assert generator.FULL_ORBIT_COUNT == verifier.FULL_ORBIT_COUNT == 35_792_567
    assert generator.FULL_SHA256 == verifier.FULL_SHA256 == FULL_SHA256


def test_canonical_representatives_cover_small_action() -> None:
    verifier = load_script("verify")
    representatives = list(verifier.canonical_masks(7, 2))
    assert len(representatives) == verifier.burnside_orbit_count(7, 2) == 3
    assert all(mask & (1 << 1) for mask in representatives)
    assert not verifier.is_canonical_mask(1 << 0, 7)
    assert not verifier.is_canonical_mask(1 << 7, 7)


def test_strong_partial_sum_verifier_handles_zero_sum_exception() -> None:
    verifier = load_script("verify")
    assert verifier.is_strong_sequencing(5, (1 << 1) | (1 << 4), [1, 4])
    assert not verifier.is_strong_sequencing(
        5, (1 << 1) | (1 << 2) | (1 << 4), [1, 4, 2]
    )
    assert not verifier.is_strong_sequencing(5, (1 << 1) | (1 << 2), [1, 1])
    assert not verifier.is_strong_sequencing(5, 1 << 0, [])
    assert not verifier.is_strong_sequencing(5, 1 << 5, [])


def test_smoke_generation_is_accepted_and_corruption_rejected(
    tmp_path: Path,
) -> None:
    witness = tmp_path / "smoke.e475"
    generated = subprocess.run(
        [
            sys.executable,
            str(EXPERIMENT / "generate.py"),
            "--max-r",
            "2",
            "--threads",
            "2",
            "--output",
            str(witness),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    verified = subprocess.run(
        [sys.executable, str(EXPERIMENT / "verify.py"), str(witness)],
        check=True,
        capture_output=True,
        text=True,
    )

    assert "orbits=33" in generated.stdout
    assert "VERIFIED" in verified.stdout
    assert "orbits=33" in verified.stdout

    corrupted = bytearray(witness.read_bytes())
    first_order_byte = len(b"E475P31\x01") + 1 + 6 + 4
    corrupted[first_order_byte] = 255
    corrupt_witness = tmp_path / "corrupt.e475"
    corrupt_witness.write_bytes(corrupted)
    rejected = subprocess.run(
        [sys.executable, str(EXPERIMENT / "verify.py"), str(corrupt_witness)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode == 1
    assert "REJECTED" in rejected.stdout
