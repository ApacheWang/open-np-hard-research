from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path


EXPERIMENT = Path(__file__).resolve().parents[1]


def load_script(name: str):
    path = EXPERIMENT / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"erdos475_{name}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_burnside_counts_match_known_p29_layers() -> None:
    verifier = load_script("verify")
    expected = [1, 1, 14, 117, 735, 3510, 13468, 42288]
    assert [verifier.burnside_orbit_count(29, r) for r in range(8)] == expected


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


def test_smoke_generation_is_accepted_by_independent_verifier(tmp_path: Path) -> None:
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

    assert "orbits=31" in generated.stdout
    assert "VERIFIED" in verified.stdout
    assert "orbits=31" in verified.stdout

    corrupted = bytearray(witness.read_bytes())
    first_order_byte = len(b"E475P29\x01") + 1 + 6 + 4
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
