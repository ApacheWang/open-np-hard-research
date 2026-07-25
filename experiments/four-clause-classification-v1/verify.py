#!/usr/bin/env python3
"""Independent standard-library check of the at-most-four-clause theorem."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from verify_common import (  # noqa: E402
    Formula,
    canonical_clauses,
    canonical_json,
    formula_data,
    iter_formulas,
    model_data,
    truth_table_solve,
)
from verify_structure import (  # noqa: E402
    KINDS,
    orbit_representative,
    predicted_formula_count,
    predicted_minimal_four_core_count,
    structural_witness,
    witness_is_valid,
)

SCHEMA_VERSION = 1
EXPERIMENT_ID = "four-clause-classification-v1"


def executable_sha256() -> str | None:
    try:
        return hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()
    except OSError:
        return None


def environment_record() -> dict[str, Any]:
    keys = (
        "PYTHONHASHSEED",
        "PYTHONUTF8",
        "LC_ALL",
        "LANG",
        "TZ",
    )
    return {
        "python": sys.version,
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
        "python_executable_sha256": executable_sha256(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "environment": {
            key: os.environ.get(key)
            for key in keys
        },
        "runtime_dependencies": [],
    }


def add_mismatch(
    mismatches: list[dict[str, Any]],
    *,
    reason: str,
    variable_count: int,
    formula: Formula | None = None,
    oracle_model: Mapping[int, bool] | None = None,
    witness: Mapping[str, Any] | None = None,
    details: Mapping[str, Any] | None = None,
) -> None:
    record: dict[str, Any] = {
        "reason": reason,
        "declared_variable_count": variable_count,
    }
    if formula is not None:
        record.update(
            formula=formula_data(formula),
            oracle={
                "status": "unsat" if oracle_model is None else "sat",
                "model": model_data(oracle_model),
            },
            classification=witness,
        )
    if details is not None:
        record["details"] = dict(details)
    mismatches.append(record)


def run(
    max_variables: int,
    command_argv: Sequence[str],
) -> dict[str, Any]:
    if max_variables < 0:
        raise ValueError("max_variables must be nonnegative")

    input_digest = hashlib.sha256()
    outcome_digest = hashlib.sha256()
    mismatches: list[dict[str, Any]] = []
    per_variable_count: list[dict[str, Any]] = []
    global_kinds: Counter[str] = Counter()
    certificate_cores: list[Formula] = []
    total_formulas = total_sat = total_unsat = case_number = 0

    for variable_count in range(max_variables + 1):
        kinds: Counter[str] = Counter()
        formula_count = sat_count = unsat_count = 0
        minimal_four_count = 0

        for formula in iter_formulas(variable_count):
            case_number += 1
            formula_count += 1
            total_formulas += 1

            input_record = {
                "declared_variable_count": variable_count,
                "formula": formula_data(formula),
            }
            input_line = canonical_json(input_record)
            input_digest.update((input_line + "\n").encode("utf-8"))
            case_id = hashlib.sha256(
                input_line.encode("utf-8")
            ).hexdigest()

            oracle_model = truth_table_solve(formula)
            oracle_unsat = oracle_model is None
            witness = structural_witness(formula)
            classifier_unsat = witness is not None
            if oracle_unsat:
                unsat_count += 1
                total_unsat += 1
            else:
                sat_count += 1
                total_sat += 1
            if witness is not None:
                kind = str(witness["kind"])
                kinds[kind] += 1
                global_kinds[kind] += 1

            witness_valid = (
                witness is None
                or witness_is_valid(formula, witness)
            )
            matches = (
                oracle_unsat == classifier_unsat
                and witness_valid
            )
            outcome_record = {
                "case_number": case_number,
                "case_id": case_id,
                **input_record,
                "oracle": {
                    "status": "unsat" if oracle_unsat else "sat",
                    "model": model_data(oracle_model),
                },
                "classification": witness,
                "witness_valid": witness_valid,
                "matches": matches,
            }
            outcome_digest.update(
                (canonical_json(outcome_record) + "\n").encode("utf-8")
            )

            if oracle_unsat != classifier_unsat:
                add_mismatch(
                    mismatches,
                    reason="status disagreement",
                    variable_count=variable_count,
                    formula=formula,
                    oracle_model=oracle_model,
                    witness=witness,
                )
            elif not witness_valid:
                add_mismatch(
                    mismatches,
                    reason="invalid structural witness",
                    variable_count=variable_count,
                    formula=formula,
                    oracle_model=oracle_model,
                    witness=witness,
                )

            if (
                len(formula) == 4
                and oracle_unsat
                and all(
                    truth_table_solve(
                        formula[:index] + formula[index + 1 :]
                    )
                    is not None
                    for index in range(4)
                )
            ):
                minimal_four_count += 1
                if variable_count == 3:
                    certificate_cores.append(formula)

        predicted_total = predicted_formula_count(variable_count)
        if formula_count != predicted_total:
            add_mismatch(
                mismatches,
                reason="formula-count disagreement",
                variable_count=variable_count,
                details={
                    "actual": formula_count,
                    "predicted": predicted_total,
                },
            )
        predicted_minimal = predicted_minimal_four_core_count(variable_count)
        if minimal_four_count != predicted_minimal:
            add_mismatch(
                mismatches,
                reason="minimal-four-core-count disagreement",
                variable_count=variable_count,
                details={
                    "actual": minimal_four_count,
                    "predicted": predicted_minimal,
                },
            )
        per_variable_count.append(
            {
                "variable_count": variable_count,
                "clause_count": len(canonical_clauses(variable_count)),
                "formula_count": formula_count,
                "predicted_formula_count": predicted_total,
                "sat_count": sat_count,
                "unsat_count": unsat_count,
                "classification_counts": {
                    kind: kinds[kind]
                    for kind in KINDS
                },
                "minimal_four_clause_core_count": minimal_four_count,
                "predicted_minimal_four_clause_core_count": predicted_minimal,
            }
        )

    representatives = sorted(
        {
            orbit_representative(formula)
            for formula in certificate_cores
        }
    )
    representative_data = [
        formula_data(formula)
        for formula in representatives
    ]
    certificate_digest = hashlib.sha256(
        canonical_json(representative_data).encode("utf-8")
    ).hexdigest()
    if max_variables >= 3:
        if len(certificate_cores) != 245:
            add_mismatch(
                mismatches,
                reason="labelled-core-certificate disagreement",
                variable_count=3,
                details={
                    "actual": len(certificate_cores),
                    "expected": 245,
                },
            )
        if len(representatives) != 11:
            add_mismatch(
                mismatches,
                reason="orbit-certificate disagreement",
                variable_count=3,
                details={
                    "actual": len(representatives),
                    "expected": 11,
                    "representatives": representative_data,
                },
            )

    return {
        "schema_version": SCHEMA_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "claim_issue": 5,
        "claim_status": "proof-draft",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "command_argv": list(command_argv),
        "environment": environment_record(),
        "domain": {
            "declared_variable_counts": [0, max_variables],
            "maximum_clause_width": 3,
            "maximum_formula_clause_count": 4,
            "nonempty_clauses": True,
            "distinct_variables_per_clause": True,
            "tautologies": False,
            "duplicate_clauses": False,
            "seed": None,
        },
        "formula_count": total_formulas,
        "sat_count": total_sat,
        "unsat_count": total_unsat,
        "classification_counts": {
            kind: global_kinds[kind]
            for kind in KINDS
        },
        "minimal_four_clause_certificate": {
            "declared_variable_count": 3,
            "labelled_core_count": len(certificate_cores),
            "signed_permutation_orbit_count": len(representatives),
            "representatives_sha256": certificate_digest,
            "representatives": representative_data,
        },
        "mismatch_count": len(mismatches),
        "input_sha256": input_digest.hexdigest(),
        "outcome_sha256": outcome_digest.hexdigest(),
        "per_variable_count": per_variable_count,
        "mismatches": mismatches,
        "scope_statement": (
            "This is a finite computational check of a separately stated "
            "fixed-clause-count proof draft. It does not prove unrestricted "
            "3-SAT tractability or imply P equals NP."
        ),
    }


def atomic_write_json(path: Path, value: object) -> None:
    rendered = json.dumps(value, ensure_ascii=True, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=".four-clause-",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(rendered)
            temporary.flush()
            os.fsync(temporary.fileno())
        temporary_path.replace(path)
    except BaseException:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


def parser() -> argparse.ArgumentParser:
    argument_parser = argparse.ArgumentParser(
        description=(
            "Check the four-clause structural theorem with an independent "
            "truth-table oracle and signed-permutation certificate."
        )
    )
    argument_parser.add_argument(
        "--max-variables",
        type=int,
        default=4,
    )
    argument_parser.add_argument(
        "--output",
        type=Path,
        required=True,
    )
    return argument_parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = parser().parse_args(argv)
    raw_argv = list(
        sys.argv
        if argv is None
        else [sys.argv[0], *argv]
    )
    command_argv = [sys.executable, *raw_argv]
    try:
        report = run(arguments.max_variables, command_argv)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    atomic_write_json(arguments.output, report)
    output_sha256 = hashlib.sha256(
        arguments.output.read_bytes()
    ).hexdigest()
    summary = {
        "formula_count": report["formula_count"],
        "sat_count": report["sat_count"],
        "unsat_count": report["unsat_count"],
        "mismatch_count": report["mismatch_count"],
        "input_sha256": report["input_sha256"],
        "outcome_sha256": report["outcome_sha256"],
        "output_sha256": output_sha256,
        "output": arguments.output.as_posix(),
    }
    print(canonical_json(summary))
    return 1 if report["mismatch_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
