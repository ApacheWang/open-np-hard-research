#!/usr/bin/env python3
"""Compile, replay, and independently check the complete RUH delta=3 kernel census.

The C++ enumerator and this verifier use only their language standard libraries and
import no project code.  The verifier independently reconstructs admissible width
profiles, checks every representative semantically, canonicalises it under signed
variable permutations, cross-checks n=3 and n=4 against the separate labelled
Python exact-cover search, and identifies the unique n=7 orbit with K2.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import itertools
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
from typing import Iterable, Mapping

from verify_common import (
    Formula,
    canonical_formula,
    canonical_json,
    deficiency,
    dyadic_weight,
    independent_certificate,
    is_hitting,
    literal_counts,
    normalize_formula,
    tight_k2,
    variables,
)
from verify_enumeration import audit_labelled_domain

EXPECTED = {
    3: {
        "profile_count": 1,
        "anchor_normalized_solution_count": 7,
        "signed_orbit_count": 3,
        "labelled_solution_count": 42,
    },
    4: {
        "profile_count": 3,
        "anchor_normalized_solution_count": 123,
        "signed_orbit_count": 10,
        "labelled_solution_count": 1_592,
    },
    5: {
        "profile_count": 6,
        "anchor_normalized_solution_count": 215,
        "signed_orbit_count": 9,
        "labelled_solution_count": 3_790,
    },
    6: {
        "profile_count": 11,
        "anchor_normalized_solution_count": 426,
        "signed_orbit_count": 4,
        "labelled_solution_count": 11_200,
    },
    7: {
        "profile_count": 21,
        "anchor_normalized_solution_count": 192,
        "signed_orbit_count": 1,
        "labelled_solution_count": 8_960,
    },
}

EXPECTED_PROFILE_LABELLED_COUNTS = {
    3: {
        (2, 2, 3, 3, 3, 3): 42,
    },
    4: {
        (2, 2, 2, 4, 4, 4, 4): 56,
        (2, 2, 3, 3, 3, 4, 4): 1_248,
        (2, 3, 3, 3, 3, 3, 3): 288,
    },
    5: {
        (2, 2, 2, 3, 5, 5, 5, 5): 160,
        (2, 2, 2, 4, 4, 4, 5, 5): 320,
        (2, 2, 3, 3, 3, 4, 5, 5): 640,
        (2, 2, 3, 3, 4, 4, 4, 4): 2_400,
        (3, 3, 3, 3, 3, 3, 3, 3): 270,
    },
    6: {
        (2, 2, 2, 3, 5, 5, 5, 6, 6): 2_560,
        (2, 2, 3, 3, 4, 4, 4, 5, 5): 7_680,
        (3, 3, 3, 3, 3, 3, 3, 4, 4): 960,
    },
    7: {
        (3, 3, 3, 3, 3, 3, 4, 4, 4, 4): 8_960,
    },
}

EXPECTED_AUTOMORPHISM_DISTRIBUTIONS = {
    3: {2: 1, 4: 1, 8: 1},
    4: {1: 1, 2: 5, 4: 2, 12: 1, 16: 1},
    5: {4: 2, 6: 1, 12: 1, 16: 3, 24: 1, 128: 1},
    6: {12: 2, 18: 1, 48: 1},
    7: {72: 1},
}

EXPECTED_TOTAL_LABELLED_SOLUTIONS = sum(
    int(domain["labelled_solution_count"]) for domain in EXPECTED.values()
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def possible_profiles(variable_count: int) -> list[list[int]]:
    clause_count = variable_count + 3
    profiles: list[list[int]] = []
    for widths in itertools.combinations_with_replacement(
        range(2, variable_count + 1), clause_count
    ):
        if sum(Fraction(1, 1 << width) for width in widths) != 1:
            continue
        if sum(widths) < 4 * variable_count:
            continue
        profiles.append(list(widths))
    return profiles


def ternary_clause_code(clause: Iterable[int], variable_count: int) -> str:
    states = ["1"] * variable_count
    for literal in clause:
        states[abs(literal) - 1] = "2" if literal > 0 else "0"
    return "".join(states)


def ternary_formula_code(formula: Formula, variable_count: int) -> tuple[str, ...]:
    return tuple(sorted(ternary_clause_code(clause, variable_count) for clause in formula))


def _encoded_formula(formula: Formula) -> tuple[tuple[tuple[int, int], ...], ...]:
    return tuple(
        tuple(
            (abs(literal) - 1, 1 if literal > 0 else -1)
            for literal in clause
        )
        for clause in formula
    )


def transformed_ternary_code(
    encoded_formula: tuple[tuple[tuple[int, int], ...], ...],
    variable_count: int,
    permutation: tuple[int, ...],
    flips: tuple[int, ...],
) -> tuple[str, ...]:
    """Apply a signed variable permutation directly to ternary clause codes."""
    transformed: list[str] = []
    for clause in encoded_formula:
        states = ["1"] * variable_count
        for old_position, sign in clause:
            new_position = permutation[old_position]
            transformed_sign = sign * flips[old_position]
            states[new_position] = "2" if transformed_sign > 0 else "0"
        transformed.append("".join(states))
    return tuple(sorted(transformed))


def automorphism_count(formula: Formula, variable_count: int) -> int:
    """Count signed variable permutations that preserve ``formula`` exactly."""
    target = ternary_formula_code(formula, variable_count)
    encoded = _encoded_formula(formula)
    count = 0
    for permutation in itertools.permutations(range(variable_count)):
        for flips in itertools.product((-1, 1), repeat=variable_count):
            if transformed_ternary_code(
                encoded,
                variable_count,
                permutation,
                flips,
            ) == target:
                count += 1
    return count


def transformed_formula(
    formula: Formula,
    new_position: Mapping[int, int],
    sign_flip: Mapping[int, int],
) -> Formula:
    transformed: list[list[int]] = []
    for clause in formula:
        target: list[int] = []
        for literal in clause:
            old = abs(literal)
            sign = 1 if literal > 0 else -1
            target.append(sign * sign_flip[old] * new_position[old])
        transformed.append(target)
    return normalize_formula(transformed)


def anchor_canonical_code(formula: Formula) -> tuple[str, ...]:
    vars_ = variables(formula)
    if vars_ != tuple(range(1, len(vars_) + 1)):
        raise ValueError("canonicalisation requires consecutive variable labels 1..n")
    variable_count = len(vars_)
    minimum_width = min(map(len, formula))
    best: tuple[str, ...] | None = None

    for anchor in formula:
        if len(anchor) != minimum_width:
            continue
        inside = sorted(abs(literal) for literal in anchor)
        outside = [variable for variable in vars_ if variable not in inside]
        anchor_sign = {abs(literal): 1 if literal > 0 else -1 for literal in anchor}
        for inside_order in itertools.permutations(inside):
            for outside_order in itertools.permutations(outside):
                for flips in itertools.product((-1, 1), repeat=len(outside_order)):
                    new_position: dict[int, int] = {}
                    sign_flip: dict[int, int] = {}
                    for index, old in enumerate(inside_order, start=1):
                        new_position[old] = index
                        sign_flip[old] = anchor_sign[old]
                    for index, (old, flip) in enumerate(
                        zip(outside_order, flips, strict=True),
                        start=minimum_width + 1,
                    ):
                        new_position[old] = index
                        sign_flip[old] = flip
                    code = ternary_formula_code(
                        transformed_formula(formula, new_position, sign_flip),
                        variable_count,
                    )
                    if best is None or code < best:
                        best = code
    if best is None:
        raise AssertionError("no minimum-width anchor inspected")
    return best


def is_nonsingular(formula: Formula) -> bool:
    counts = literal_counts(formula)
    return all(
        counts[variable] >= 2 and counts[-variable] >= 2
        for variable in variables(formula)
    )


def profile_of(formula: Formula) -> tuple[int, ...]:
    return tuple(sorted(map(len, formula)))


def _record_mismatch(
    mismatches: list[dict[str, object]],
    kind: str,
    **detail: object,
) -> None:
    mismatches.append({"kind": kind, **detail})


def verify_census(
    raw: Mapping[str, object],
    *,
    labelled_domains: Mapping[int, Mapping[str, object]] | None = None,
) -> dict[str, object]:
    mismatches: list[dict[str, object]] = []
    if raw.get("schema_version") != 1:
        _record_mismatch(mismatches, "schema-version", actual=raw.get("schema_version"))
    if raw.get("experiment_id") != "uhit-delta-three-kernel-census-v1":
        _record_mismatch(mismatches, "experiment-id", actual=raw.get("experiment_id"))

    raw_domains = raw.get("domains")
    if not isinstance(raw_domains, list):
        raise ValueError("census output has no domains list")

    by_n: dict[int, Mapping[str, object]] = {}
    representative_payload: list[dict[str, object]] = []
    profile_payload: list[dict[str, object]] = []
    verified_domains: list[dict[str, object]] = []
    labelled_solution_counts: dict[int, int] = {}

    for raw_domain in raw_domains:
        if not isinstance(raw_domain, Mapping):
            raise ValueError("domain entry is not an object")
        n = int(raw_domain["variable_count"])
        by_n[n] = raw_domain
        expected = EXPECTED.get(n)
        if expected is None:
            _record_mismatch(mismatches, "unexpected-variable-count", variable_count=n)
            continue
        clause_count = int(raw_domain["clause_count"])
        if clause_count != n + 3:
            _record_mismatch(
                mismatches,
                "clause-count",
                variable_count=n,
                expected=n + 3,
                actual=clause_count,
            )

        raw_profiles = raw_domain.get("profiles")
        if not isinstance(raw_profiles, list):
            raise ValueError("domain profiles are not a list")
        actual_profiles = [list(map(int, profile["widths"])) for profile in raw_profiles]
        expected_profiles = possible_profiles(n)
        if actual_profiles != expected_profiles:
            _record_mismatch(
                mismatches,
                "width-profiles",
                variable_count=n,
                expected=expected_profiles,
                actual=actual_profiles,
            )

        profile_orbit_counts: Counter[tuple[int, ...]] = Counter()
        profile_normalized_total = 0
        raw_profile_records: dict[tuple[int, ...], dict[str, int]] = {}
        for profile in raw_profiles:
            widths = tuple(map(int, profile["widths"]))
            normalized_count = int(profile["anchor_normalized_solution_count"])
            orbit_count = int(profile["signed_orbit_count"])
            search_nodes = int(profile["search_nodes"])
            if normalized_count < orbit_count or orbit_count < 0 or search_nodes <= 0:
                _record_mismatch(
                    mismatches,
                    "profile-counts",
                    variable_count=n,
                    profile=list(widths),
                    normalized=normalized_count,
                    orbits=orbit_count,
                    search_nodes=search_nodes,
                )
            profile_normalized_total += normalized_count
            profile_orbit_counts[widths] = orbit_count
            raw_profile_records[widths] = {
                "anchor_normalized_solution_count": normalized_count,
                "signed_orbit_count": orbit_count,
                "search_nodes": search_nodes,
            }

        raw_representatives = raw_domain.get("representatives")
        if not isinstance(raw_representatives, list):
            raise ValueError("domain representatives are not a list")
        representative_codes: set[tuple[str, ...]] = set()
        actual_representatives_by_profile: Counter[tuple[int, ...]] = Counter()
        labelled_by_profile: Counter[tuple[int, ...]] = Counter()
        automorphism_distribution: Counter[int] = Counter()
        labelled_solution_count = 0
        signed_group_order = (1 << n) * math.factorial(n)

        for index, raw_formula in enumerate(raw_representatives):
            try:
                formula = normalize_formula(raw_formula)
            except (TypeError, ValueError) as error:
                _record_mismatch(
                    mismatches,
                    "invalid-representative",
                    variable_count=n,
                    representative_index=index,
                    error=str(error),
                )
                continue
            code = ternary_formula_code(formula, n)
            canonical = anchor_canonical_code(formula)
            if code != canonical:
                _record_mismatch(
                    mismatches,
                    "noncanonical-representative",
                    variable_count=n,
                    representative_index=index,
                    actual=list(code),
                    canonical=list(canonical),
                )
            if canonical in representative_codes:
                _record_mismatch(
                    mismatches,
                    "duplicate-orbit",
                    variable_count=n,
                    representative_index=index,
                )
            representative_codes.add(canonical)

            certificate = independent_certificate(formula)
            properties = {
                "variables": variables(formula) == tuple(range(1, n + 1)),
                "clause_count": len(formula) == n + 3,
                "deficiency": deficiency(formula) == 3,
                "hitting": is_hitting(formula),
                "weight": dyadic_weight(formula) == 1,
                "nonsingular": is_nonsingular(formula),
                "certificate": certificate.get("accepted") is True,
                "zero_step_kernel": len(certificate.get("trace", [])) == 0,
                "deletion_witnesses": certificate.get("deletion_witnesses_valid") is True,
            }
            if not all(properties.values()):
                _record_mismatch(
                    mismatches,
                    "representative-properties",
                    variable_count=n,
                    representative_index=index,
                    properties=properties,
                    formula=canonical_formula(formula),
                )

            automorphisms = automorphism_count(formula, n)
            if automorphisms <= 0 or signed_group_order % automorphisms:
                _record_mismatch(
                    mismatches,
                    "automorphism-order",
                    variable_count=n,
                    representative_index=index,
                    group_order=signed_group_order,
                    automorphism_order=automorphisms,
                )
                labelled_orbit_size = 0
            else:
                labelled_orbit_size = signed_group_order // automorphisms

            widths = profile_of(formula)
            actual_representatives_by_profile[widths] += 1
            labelled_by_profile[widths] += labelled_orbit_size
            automorphism_distribution[automorphisms] += 1
            labelled_solution_count += labelled_orbit_size
            representative_payload.append(
                {
                    "variable_count": n,
                    "profile": list(widths),
                    "formula": canonical_formula(formula),
                    "automorphism_order": automorphisms,
                    "labelled_orbit_size": labelled_orbit_size,
                }
            )

        if actual_representatives_by_profile != profile_orbit_counts:
            _record_mismatch(
                mismatches,
                "profile-orbit-distribution",
                variable_count=n,
                expected={str(key): value for key, value in profile_orbit_counts.items()},
                actual={str(key): value for key, value in actual_representatives_by_profile.items()},
            )

        expected_profile_labelled = EXPECTED_PROFILE_LABELLED_COUNTS[n]
        observed_nonzero_profile_labelled = {
            widths: count for widths, count in labelled_by_profile.items() if count
        }
        if observed_nonzero_profile_labelled != expected_profile_labelled:
            _record_mismatch(
                mismatches,
                "profile-labelled-distribution",
                variable_count=n,
                expected={str(key): value for key, value in expected_profile_labelled.items()},
                actual={
                    str(key): value
                    for key, value in observed_nonzero_profile_labelled.items()
                },
            )

        expected_automorphisms = EXPECTED_AUTOMORPHISM_DISTRIBUTIONS[n]
        if dict(automorphism_distribution) != expected_automorphisms:
            _record_mismatch(
                mismatches,
                "automorphism-distribution",
                variable_count=n,
                expected={str(key): value for key, value in expected_automorphisms.items()},
                actual={
                    str(key): value
                    for key, value in sorted(automorphism_distribution.items())
                },
            )

        for widths in actual_profiles:
            profile_key = tuple(widths)
            record = raw_profile_records[profile_key]
            profile_payload.append(
                {
                    "variable_count": n,
                    "widths": widths,
                    **record,
                    "labelled_solution_count": labelled_by_profile[profile_key],
                }
            )

        raw_observed = {
            "profile_count": int(raw_domain["profile_count"]),
            "anchor_normalized_solution_count": int(
                raw_domain["anchor_normalized_solution_count"]
            ),
            "signed_orbit_count": int(raw_domain["signed_orbit_count"]),
        }
        expected_raw = {
            key: int(expected[key])
            for key in (
                "profile_count",
                "anchor_normalized_solution_count",
                "signed_orbit_count",
            )
        }
        if raw_observed != expected_raw:
            _record_mismatch(
                mismatches,
                "domain-totals",
                variable_count=n,
                expected=expected_raw,
                actual=raw_observed,
            )
        if labelled_solution_count != int(expected["labelled_solution_count"]):
            _record_mismatch(
                mismatches,
                "labelled-solution-count",
                variable_count=n,
                expected=expected["labelled_solution_count"],
                actual=labelled_solution_count,
            )
        if profile_normalized_total != raw_observed["anchor_normalized_solution_count"]:
            _record_mismatch(
                mismatches,
                "normalized-profile-sum",
                variable_count=n,
                expected=raw_observed["anchor_normalized_solution_count"],
                actual=profile_normalized_total,
            )
        if sum(labelled_by_profile.values()) != labelled_solution_count:
            _record_mismatch(
                mismatches,
                "labelled-profile-sum",
                variable_count=n,
                expected=labelled_solution_count,
                actual=sum(labelled_by_profile.values()),
            )
        if len(representative_codes) != raw_observed["signed_orbit_count"]:
            _record_mismatch(
                mismatches,
                "representative-count",
                variable_count=n,
                expected=raw_observed["signed_orbit_count"],
                actual=len(representative_codes),
            )

        labelled_solution_counts[n] = labelled_solution_count
        verified_domains.append(
            {
                "variable_count": n,
                **raw_observed,
                "labelled_solution_count": labelled_solution_count,
                "automorphism_order_distribution": {
                    str(order): count
                    for order, count in sorted(automorphism_distribution.items())
                },
                "labelled_solution_count_by_profile": [
                    {
                        "widths": list(widths),
                        "labelled_solution_count": labelled_by_profile[widths],
                    }
                    for widths in sorted(raw_profile_records)
                ],
                "representatives_valid": len(representative_codes),
            }
        )

    if set(by_n) != set(EXPECTED):
        _record_mismatch(
            mismatches,
            "domain-set",
            expected=sorted(EXPECTED),
            actual=sorted(by_n),
        )
    if int(raw.get("total_signed_orbit_count", -1)) != 27:
        _record_mismatch(
            mismatches,
            "total-orbit-count",
            expected=27,
            actual=raw.get("total_signed_orbit_count"),
        )
    total_labelled_solution_count = sum(labelled_solution_counts.values())
    if total_labelled_solution_count != EXPECTED_TOTAL_LABELLED_SOLUTIONS:
        _record_mismatch(
            mismatches,
            "total-labelled-solution-count",
            expected=EXPECTED_TOTAL_LABELLED_SOLUTIONS,
            actual=total_labelled_solution_count,
        )

    cross_checks: dict[str, object] = {}
    if labelled_domains is None:
        labelled_domains = {n: audit_labelled_domain(n) for n in (3, 4)}
    for n in (3, 4):
        domain = by_n[n]
        cpp_codes = {
            anchor_canonical_code(normalize_formula(formula))
            for formula in domain["representatives"]  # type: ignore[index]
        }
        python_domain = labelled_domains[n]
        python_codes = {
            anchor_canonical_code(normalize_formula(orbit["representative"]))
            for orbit in python_domain["orbits"]  # type: ignore[index]
        }
        orbit_matched = cpp_codes == python_codes
        python_labelled_count = int(python_domain["nonsingular_count"])
        labelled_matched = labelled_solution_counts[n] == python_labelled_count
        cross_checks[f"n{n}_python_labelled_orbits"] = {
            "matched": orbit_matched,
            "cpp_orbits": len(cpp_codes),
            "python_orbits": len(python_codes),
        }
        cross_checks[f"n{n}_orbit_stabilizer_labelled_count"] = {
            "matched": labelled_matched,
            "orbit_stabilizer_count": labelled_solution_counts[n],
            "python_full_labelled_count": python_labelled_count,
        }
        if not orbit_matched:
            _record_mismatch(
                mismatches,
                "python-labelled-cross-check",
                variable_count=n,
                cpp_only=[list(code) for code in sorted(cpp_codes - python_codes)],
                python_only=[list(code) for code in sorted(python_codes - cpp_codes)],
            )
        if not labelled_matched:
            _record_mismatch(
                mismatches,
                "python-labelled-count-cross-check",
                variable_count=n,
                orbit_stabilizer_count=labelled_solution_counts[n],
                python_full_labelled_count=python_labelled_count,
            )

    n7_representatives = by_n[7]["representatives"]  # type: ignore[index]
    n7_codes = {
        anchor_canonical_code(normalize_formula(formula))
        for formula in n7_representatives
    }
    k2_code = anchor_canonical_code(tight_k2())
    k2_matched = n7_codes == {k2_code}
    cross_checks["n7_unique_orbit_is_k2"] = {
        "matched": k2_matched,
        "orbit_count": len(n7_codes),
        "automorphism_order": next(
            (
                item["automorphism_order"]
                for item in representative_payload
                if item["variable_count"] == 7
            ),
            None,
        ),
        "labelled_orbit_size": labelled_solution_counts.get(7),
    }
    if not k2_matched:
        _record_mismatch(
            mismatches,
            "k2-cross-check",
            expected=list(k2_code),
            actual=[list(code) for code in sorted(n7_codes)],
        )

    profile_payload.sort(key=lambda item: (item["variable_count"], item["widths"]))
    representative_payload.sort(
        key=lambda item: (
            item["variable_count"],
            item["profile"],
            canonical_json(item["formula"]),
        )
    )
    profiles_sha256 = hashlib.sha256(
        canonical_json(profile_payload).encode("utf-8")
    ).hexdigest()
    representatives_sha256 = hashlib.sha256(
        canonical_json(representative_payload).encode("utf-8")
    ).hexdigest()
    semantic_payload = {
        "domains": verified_domains,
        "total_labelled_solution_count": total_labelled_solution_count,
        "profiles_sha256": profiles_sha256,
        "representatives_sha256": representatives_sha256,
        "cross_checks": cross_checks,
    }
    semantic_sha256 = hashlib.sha256(
        canonical_json(semantic_payload).encode("utf-8")
    ).hexdigest()

    return {
        "domains": verified_domains,
        "total_labelled_solution_count": total_labelled_solution_count,
        "profiles_sha256": profiles_sha256,
        "representatives_sha256": representatives_sha256,
        "cross_checks": cross_checks,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "semantic_sha256": semantic_sha256,
    }


def run_census(
    source: Path,
    *,
    compiler: str = "c++",
    labelled_domains: Mapping[int, Mapping[str, object]] | None = None,
) -> dict[str, object]:
    compiler_path = shutil.which(compiler)
    if compiler_path is None:
        raise RuntimeError(f"C++ compiler not found: {compiler}")
    compile_argv = [
        compiler_path,
        "-O3",
        "-std=c++20",
        "-Wall",
        "-Wextra",
        "-pedantic",
        str(source),
        "-o",
    ]
    with tempfile.TemporaryDirectory(prefix="uhit-kernel-census-") as directory:
        binary = Path(directory) / "kernel-census"
        completed_compile = subprocess.run(
            [*compile_argv, str(binary)],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed_compile.returncode != 0:
            raise RuntimeError(
                "kernel census compilation failed:\n"
                + completed_compile.stdout
                + completed_compile.stderr
            )
        if completed_compile.stdout or completed_compile.stderr:
            raise RuntimeError(
                "kernel census compilation produced warnings or unexpected output:\n"
                + completed_compile.stdout
                + completed_compile.stderr
            )
        completed_run = subprocess.run(
            [str(binary), "--min-variable", "3", "--max-variable", "7"],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed_run.returncode != 0:
            raise RuntimeError(
                "kernel census execution failed:\n"
                + completed_run.stdout
                + completed_run.stderr
            )
        if completed_run.stderr:
            raise RuntimeError(
                "kernel census execution produced unexpected stderr:\n"
                + completed_run.stderr
            )
        raw = json.loads(completed_run.stdout)

    verification = verify_census(raw, labelled_domains=labelled_domains)
    compiler_version = subprocess.run(
        [compiler_path, "--version"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()[0]
    return {
        "schema_version": 1,
        "experiment_id": "uhit-delta-three-kernel-census-v1",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": source.as_posix(),
        "source_sha256": sha256_file(source),
        "compiler": {
            "requested": compiler,
            "path": compiler_path,
            "version": compiler_version,
            "binary_sha256": sha256_file(Path(compiler_path)),
            "compile_argv": [*compile_argv, "<temporary-binary>"],
        },
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "environment": {
                name: os.environ.get(name)
                for name in ("PYTHONHASHSEED", "PYTHONUTF8", "LC_ALL", "LANG", "TZ")
            },
        },
        "census": raw,
        "verification": verification,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("experiments/uhit-delta-three-v1/kernel_census.cpp"),
    )
    parser.add_argument("--compiler", default="c++")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    report = run_census(args.source, compiler=args.compiler)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )
    summary = {
        "domains": report["verification"]["domains"],
        "total_labelled_solution_count": report["verification"][
            "total_labelled_solution_count"
        ],
        "mismatch_count": report["verification"]["mismatch_count"],
        "profiles_sha256": report["verification"]["profiles_sha256"],
        "representatives_sha256": report["verification"]["representatives_sha256"],
        "semantic_sha256": report["verification"]["semantic_sha256"],
        "output": args.output.as_posix(),
    }
    print(canonical_json(summary))
    return 1 if report["verification"]["mismatch_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
