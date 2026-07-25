#!/usr/bin/env python3
"""Independent verification for the deficiency-one/two MU certificate track.

All helper modules in this directory use only the Python standard library and
never import project code. The exhaustive part includes the empty clause and
every canonical, non-tautological clause of width one through three over
variables {1,2,3}. The generated part independently reverses strict singular DP
steps.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import itertools
import json
import os
import platform
import sys
from collections import Counter
from pathlib import Path

from verify_common import (
    canonical_formula,
    canonical_json,
    deficiency,
    minimally_unsatisfiable,
    variables,
)
from verify_generation import build_generated_cases, canonical_clauses, sha256_file
from verify_normal_forms import independent_classifier


def run(max_variable: int, generated_count: int, seed: int) -> dict[str, object]:
    clauses = canonical_clauses(max_variable)
    input_digest = hashlib.sha256()
    outcome_digest = hashlib.sha256()
    mismatches: list[dict[str, object]] = []
    counts: Counter[str] = Counter()
    per_deficiency = {"1": Counter(), "2": Counter()}

    maximum_clause_count = max_variable + 2
    case_number = 0
    for clause_count in range(maximum_clause_count + 1):
        for selected in itertools.combinations(clauses, clause_count):
            formula = frozenset(selected)
            delta = deficiency(formula)
            if delta not in (1, 2):
                continue
            case_number += 1
            input_record = {
                "case_number": case_number,
                "formula": canonical_formula(formula),
                "deficiency": delta,
            }
            input_digest.update((canonical_json(input_record) + "\n").encode())
            oracle, oracle_data = minimally_unsatisfiable(formula)
            classified = independent_classifier(formula)
            accepted = bool(classified["accepted"])
            outcome = {
                **input_record,
                "oracle_minimally_unsat": oracle,
                "classifier": classified,
            }
            outcome_digest.update((canonical_json(outcome) + "\n").encode())
            counts["formula_count"] += 1
            counts["mu_count"] += int(oracle)
            counts["accepted_count"] += int(accepted)
            per = per_deficiency[str(delta)]
            per["formula_count"] += 1
            per["mu_count"] += int(oracle)
            per["accepted_count"] += int(accepted)
            if oracle != accepted:
                mismatches.append({**outcome, "oracle_detail": oracle_data})

    generated_digest = hashlib.sha256()
    generated_mismatches: list[dict[str, object]] = []
    generated = build_generated_cases(seed, generated_count)
    generated_summary = Counter()
    for index, formula in enumerate(generated, start=1):
        classified = independent_classifier(formula)
        record = {
            "case_number": index,
            "formula": canonical_formula(formula),
            "deficiency": deficiency(formula),
            "classifier": classified,
        }
        generated_digest.update((canonical_json(record) + "\n").encode())
        generated_summary["case_count"] += 1
        generated_summary["accepted_count"] += int(bool(classified["accepted"]))
        generated_summary["maximum_variable_count"] = max(
            generated_summary["maximum_variable_count"], len(variables(formula))
        )
        generated_summary["maximum_clause_count"] = max(
            generated_summary["maximum_clause_count"], len(formula)
        )
        if not classified["accepted"]:
            generated_mismatches.append(record)

    return {
        "schema_version": 1,
        "experiment_id": "mu-low-deficiency-v1",
        "claim_issue": 7,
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
        "exhaustive_domain": {
            "variable_labels": [1, max_variable],
            "maximum_clause_width": 3,
            "maximum_clause_count": maximum_clause_count,
            "actual_deficiencies": [1, 2],
            "nonempty_input_clauses": False,
            "empty_clause_included": True,
            "distinct_variables_per_clause": True,
            "tautologies": False,
            "duplicate_clauses": False,
        },
        "formula_count": counts["formula_count"],
        "minimally_unsat_count": counts["mu_count"],
        "accepted_count": counts["accepted_count"],
        "per_deficiency": {
            key: dict(value) for key, value in per_deficiency.items()
        },
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "input_sha256": input_digest.hexdigest(),
        "outcome_sha256": outcome_digest.hexdigest(),
        "generated_positive_domain": {
            "seed": seed,
            "construction": "independent inverse strict singular-DP extensions",
            **dict(generated_summary),
            "sha256": generated_digest.hexdigest(),
            "mismatch_count": len(generated_mismatches),
            "mismatches": generated_mismatches,
        },
        "scope": (
            "The experiment checks a finite domain and generated positive corpus. "
            "The arbitrary-size classification is a literature theorem; this run "
            "does not prove P versus NP or unrestricted polynomial-time SAT."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-variable", type=int, default=3)
    parser.add_argument("--generated-count", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20260725)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.max_variable < 1 or args.max_variable > 3:
        parser.error("the recorded exhaustive implementation supports max-variable 1..3")
    if args.generated_count < 0:
        parser.error("generated-count must be nonnegative")
    report = run(args.max_variable, args.generated_count, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    summary = {
        "formula_count": report["formula_count"],
        "minimally_unsat_count": report["minimally_unsat_count"],
        "mismatch_count": report["mismatch_count"],
        "input_sha256": report["input_sha256"],
        "outcome_sha256": report["outcome_sha256"],
        "generated_mismatch_count": report["generated_positive_domain"]["mismatch_count"],
        "output": args.output.as_posix(),
    }
    print(canonical_json(summary))
    return 1 if report["mismatch_count"] or report["generated_positive_domain"]["mismatch_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
