#!/usr/bin/env python3
"""Independent verification for UHIT clause-sets of deficiency three.

No project modules are imported.  The verifier enumerates the complete labelled
exact-cover domains for three and four actual variables, quotients nonsingular
kernels by signed variable permutations, exercises arbitrary-size inverse
singular extensions from the tight seven-variable K2 kernel, and checks invalid
and tampered negative cases.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
import platform
import random
import sys
from pathlib import Path

from verify_common import (
    Formula,
    canonical_formula,
    canonical_json,
    independent_certificate,
    normalize_formula,
    split_clause,
    tight_k2,
    variables,
    verify_independent_certificate,
)
from verify_enumeration import audit_labelled_domain


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def generated_corpus(seed: int, count: int, max_extensions: int) -> dict[str, object]:
    rng = random.Random(seed)
    base = tight_k2()
    base_hash = independent_certificate(base)["kernel"]["formula_sha256"]
    digest = hashlib.sha256()
    mismatches: list[dict[str, object]] = []
    maximum_variable_count = 0
    maximum_clause_count = 0

    for case_number in range(1, count + 1):
        formula: Formula = base
        extension_count = 1 + rng.randrange(max_extensions)
        next_variable = 8
        for _ in range(extension_count):
            ordered = sorted(formula, key=lambda clause: canonical_json(sorted(clause)))
            selected = ordered[rng.randrange(len(ordered))]
            formula = split_clause(formula, selected, next_variable)
            next_variable += 1
        first = independent_certificate(formula, reduction_order="first")
        last = independent_certificate(formula, reduction_order="last")
        record = {
            "case_number": case_number,
            "formula": canonical_formula(formula),
            "extension_count": extension_count,
            "first_steps": len(first.get("trace", [])),
            "last_steps": len(last.get("trace", [])),
            "first_kernel_sha256": first.get("kernel", {}).get("formula_sha256"),
            "last_kernel_sha256": last.get("kernel", {}).get("formula_sha256"),
        }
        digest.update((canonical_json(record) + "\n").encode("utf-8"))
        maximum_variable_count = max(maximum_variable_count, len(variables(formula)))
        maximum_clause_count = max(maximum_clause_count, len(formula))
        if (
            first.get("accepted") is not True
            or last.get("accepted") is not True
            or first.get("kernel", {}).get("formula_sha256") != base_hash
            or last.get("kernel", {}).get("formula_sha256") != base_hash
            or first.get("deletion_witnesses_valid") is not True
            or last.get("deletion_witnesses_valid") is not True
        ):
            mismatches.append({**record, "first": first, "last": last})

    return {
        "seed": seed,
        "case_count": count,
        "max_extensions": max_extensions,
        "maximum_variable_count": maximum_variable_count,
        "maximum_clause_count": maximum_clause_count,
        "tight_kernel_sha256": base_hash,
        "sha256": digest.hexdigest(),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }


def negative_cases() -> dict[str, object]:
    base = tight_k2()
    ordered_base = sorted(base, key=lambda clause: canonical_json(sorted(clause)))
    wrong_deficiency = frozenset(ordered_base[1:])
    non_hitting = normalize_formula([[1], [-1], [2], [-2], [3], [-3]])
    incomplete_cover = normalize_formula(
        [
            [1, 2, 3],
            [1, 2, -3],
            [1, -2, 3],
            [1, -2, -3],
            [-1, 2, 3],
            [-1, 2, -3],
        ]
    )
    extended = split_clause(base, ordered_base[0], 8)
    valid = independent_certificate(extended)
    changed_trace = copy.deepcopy(valid)
    changed_trace["trace"][0]["after_sha256"] = "0" * 64
    changed_kernel = copy.deepcopy(valid)
    changed_kernel["kernel"]["variable_count"] = 6

    malformed_rejected = False
    try:
        normalize_formula([[0]])
    except ValueError:
        malformed_rejected = True

    checks = [
        {
            "name": "wrong-deficiency",
            "actual": independent_certificate(wrong_deficiency).get("reason"),
            "expected": "deficiency-not-three",
        },
        {
            "name": "non-hitting",
            "actual": independent_certificate(non_hitting).get("reason"),
            "expected": "not-hitting",
        },
        {
            "name": "hitting-incomplete-cover",
            "actual": independent_certificate(incomplete_cover).get("reason"),
            "expected": "hitting-weight-not-one",
        },
        {
            "name": "valid-certificate",
            "actual": verify_independent_certificate(valid),
            "expected": True,
        },
        {
            "name": "tampered-trace",
            "actual": verify_independent_certificate(changed_trace),
            "expected": False,
        },
        {
            "name": "tampered-kernel",
            "actual": verify_independent_certificate(changed_kernel),
            "expected": False,
        },
        {
            "name": "malformed-literal",
            "actual": malformed_rejected,
            "expected": True,
        },
    ]
    digest = hashlib.sha256()
    for check in checks:
        digest.update((canonical_json(check) + "\n").encode("utf-8"))
    failures = [check for check in checks if check["actual"] != check["expected"]]
    return {
        "case_count": len(checks),
        "passed_count": len(checks) - len(failures),
        "sha256": digest.hexdigest(),
        "failure_count": len(failures),
        "failures": failures,
        "checks": checks,
    }


def run(max_variable: int, generated_count: int, seed: int, max_extensions: int) -> dict[str, object]:
    domains = [audit_labelled_domain(n) for n in range(3, max_variable + 1)]
    generated = generated_corpus(seed, generated_count, max_extensions)
    negatives = negative_cases()
    mismatch_count = sum(int(domain["mismatch_count"]) for domain in domains)
    mismatch_count += int(generated["mismatch_count"])
    mismatch_count += int(negatives["failure_count"])

    semantic_payload = {
        "domains": domains,
        "generated_positive_domain": generated,
        "negative_cases": negatives,
    }
    semantic_sha256 = hashlib.sha256(canonical_json(semantic_payload).encode("utf-8")).hexdigest()
    return {
        "schema_version": 1,
        "experiment_id": "uhit-delta-three-v1",
        "claim_issue": 9,
        "claim_status": "literature-backed-integration",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_argv": list(sys.argv),
        "environment": {
            "python": sys.version,
            "python_executable": sys.executable,
            "python_executable_sha256": sha256_file(Path(sys.executable)),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "runtime_dependencies": [],
            "environment": {
                name: os.environ.get(name)
                for name in ("PYTHONHASHSEED", "PYTHONUTF8", "LC_ALL", "LANG", "TZ")
            },
        },
        "kernel_bound": {
            "maximum_variables": 7,
            "maximum_clauses": 10,
            "status": "attributed-literature-theorem",
        },
        "labelled_exact_cover_domains": domains,
        "generated_positive_domain": generated,
        "negative_cases": negatives,
        "mismatch_count": mismatch_count,
        "semantic_sha256": semantic_sha256,
        "scope": (
            "The finite enumeration and generated corpus are falsification and regression evidence. "
            "The seven-variable bound is a cited theorem for UHIT deficiency three, not a result "
            "inferred from this computation and not an unrestricted SAT or P-versus-NP claim."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-variable", type=int, default=4)
    parser.add_argument("--generated-count", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=20260725)
    parser.add_argument("--max-extensions", type=int, default=24)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.max_variable < 3 or args.max_variable > 4:
        parser.error("the recorded exact-cover implementation supports max-variable 3..4")
    if args.generated_count < 0:
        parser.error("generated-count must be nonnegative")
    if args.max_extensions < 1:
        parser.error("max-extensions must be positive")

    report = run(args.max_variable, args.generated_count, args.seed, args.max_extensions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    summary = {
        "domains": [
            {
                "n": domain["variable_count"],
                "labelled": domain["labelled_count"],
                "nonsingular": domain["nonsingular_count"],
                "orbits": domain["signed_orbit_count"],
            }
            for domain in report["labelled_exact_cover_domains"]
        ],
        "generated_count": report["generated_positive_domain"]["case_count"],
        "mismatch_count": report["mismatch_count"],
        "semantic_sha256": report["semantic_sha256"],
        "output": args.output.as_posix(),
    }
    print(canonical_json(summary))
    return 1 if report["mismatch_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
