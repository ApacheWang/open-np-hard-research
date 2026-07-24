#!/usr/bin/env python3
"""Independent verifier for DPLL Agreement v1.

This module uses only the Python standard library and never imports project
solver code. It checks the full finite domain with a truth-table oracle,
validates every SAT model, and independently replays deterministic DPLL on a
commit-selected shard (or all cases with --full-dpll).
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

CODE = "aeaac15a822ce96a42b3c401100d1caf0cb3f885"
EVIDENCE = "fccd852ec984fc853fa87e92c49aba85e6947a8b"
FILE_SHA256 = "6303992c6576db55bc4d69f38d5de187b0b32948c9ded1a9f947f06c8737c8c2"
GIT_BLOB_SHA1 = "975eb0e54b8d06de1d7b4521c9d1e927f5aeee6f"
INPUT_SHA256 = "1b8aca8519ae85b3c35be83ea78b86c4715a2f1aaf28cf1d0e336da6de9df147"
OUTCOME_SHA256 = "9b8b9d5580b8d1a2a79f2c50198aabab4cb14bf0ba53a3538a7c7a90eb4d8284"
DEFAULT_SHARDS = 16
DEFAULT_SHARD = int(hashlib.sha256(EVIDENCE.encode()).hexdigest(), 16) % DEFAULT_SHARDS
DEFAULT_SHARD_SUMMARY = {
    "case_count": 191,
    "sat_count": 185,
    "unsat_count": 6,
    "input_sha256": "a037ae7eb4a29b7d09bdb4a09bde2c11556f9d36e2848391f1f5e5c950c765e5",
}
Formula = tuple[tuple[int, ...], ...]
Json = dict[str, Any]


def cjson(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()  # noqa: S324


def clauses(variable_count: int) -> tuple[tuple[int, ...], ...]:
    result: list[tuple[int, ...]] = []
    for width in range(1, min(3, variable_count) + 1):
        for selected in itertools.combinations(range(1, variable_count + 1), width):
            for signs in itertools.product((-1, 1), repeat=width):
                result.append(tuple(v * s for v, s in zip(selected, signs, strict=True)))
    return tuple(result)


def domain() -> Iterable[tuple[int, Formula]]:
    for variable_count in range(4):
        pool = clauses(variable_count)
        for width in range(min(3, len(pool)) + 1):
            for formula in itertools.combinations(pool, width):
                yield variable_count, formula


def evaluate(formula: Formula, model: Mapping[int, bool]) -> bool:
    return all(any(model.get(abs(lit)) is (lit > 0) for lit in clause) for clause in formula)


def truth_model(formula: Formula) -> dict[int, bool] | None:
    variables = sorted({abs(lit) for clause in formula for lit in clause})
    for values in itertools.product((False, True), repeat=len(variables)):
        model = dict(zip(variables, values, strict=True))
        if evaluate(formula, model):
            return model
    return None


def literal_key(lit: int) -> tuple[int, bool]:
    return abs(lit), lit < 0


def normalize(formula: Formula) -> tuple[frozenset[int], ...]:
    result = []
    for clause in formula:
        item = frozenset(clause)
        if not any(-lit in item for lit in item):
            result.append(item)
    return tuple(result)


def apply_literal(clauses_: tuple[frozenset[int], ...], lit: int) -> tuple[frozenset[int], ...] | None:
    result = []
    for clause in clauses_:
        if lit in clause:
            continue
        reduced = clause - {-lit}
        if not reduced:
            return None
        result.append(reduced)
    return tuple(result)


def dpll_search(clauses_: tuple[frozenset[int], ...], model: dict[int, bool], variables: tuple[int, ...]) -> dict[int, bool] | None:
    while clauses_:
        units = sorted((next(iter(c)) for c in clauses_ if len(c) == 1), key=literal_key)
        if not units:
            break
        lit = units[0]
        var, value = abs(lit), lit > 0
        if var in model and model[var] is not value:
            return None
        clauses_ = apply_literal(clauses_, lit)
        if clauses_ is None:
            return None
        model = {**model, var: value}
    if not clauses_:
        return {var: model.get(var, False) for var in variables}
    var = min(abs(lit) for clause in clauses_ for lit in clause if abs(lit) not in model)
    # Project stack pushes True then False, so LIFO explores False first.
    for value in (False, True):
        reduced = apply_literal(clauses_, var if value else -var)
        if reduced is not None:
            answer = dpll_search(reduced, {**model, var: value}, variables)
            if answer is not None:
                return answer
    return None


def dpll_model(formula: Formula) -> dict[int, bool] | None:
    variables = tuple(sorted({abs(lit) for clause in formula for lit in clause}))
    model = dpll_search(normalize(formula), {}, variables)
    if model is not None and not evaluate(formula, model):
        raise AssertionError("independent DPLL returned an invalid model")
    return model


def json_model(value: object) -> dict[int, bool]:
    if type(value) is not dict:
        raise ValueError("model is not a JSON object")
    result: dict[int, bool] = {}
    for key, item in value.items():
        if type(key) is not str or not key.isdigit() or key == "0" or str(int(key)) != key:
            raise ValueError(f"invalid model key {key!r}")
        if type(item) is not bool:
            raise ValueError(f"invalid model value for {key!r}")
        result[int(key)] = item
    return result


def model_json(model: Mapping[int, bool] | None) -> Json | None:
    return None if model is None else {str(k): model[k] for k in sorted(model)}


def add_error(errors: list[Json], category: str, message: str, case: Mapping[str, Any] | None = None, **extra: object) -> None:
    item: Json = {"category": category, "message": message, **extra}
    if case is not None:
        item.update({
            "case_number": case.get("case_number"), "case_id": case.get("case_id"),
            "variable_count": case.get("variable_count"), "formula": case.get("formula"),
            "published_brute_force": case.get("brute_force"), "published_dpll": case.get("dpll"),
        })
    errors.append(item)


def check_outcome(case: Mapping[str, Any], name: str, formula: Formula, oracle: Mapping[int, bool] | None, errors: list[Json]) -> None:
    outcome = case.get(name)
    expected = "sat" if oracle is not None else "unsat"
    if type(outcome) is not dict:
        add_error(errors, "schema", f"{name} outcome is not an object", case)
        return
    if outcome.get("status") != expected:
        add_error(errors, "solver-status", f"{name}: {outcome.get('status')!r} != {expected!r}", case)
        return
    if expected == "unsat":
        if outcome.get("model") is not None or outcome.get("model_valid") is not None:
            add_error(errors, "unsat-shape", f"{name} has a model for UNSAT", case)
        return
    try:
        model = json_model(outcome.get("model"))
    except ValueError as exc:
        add_error(errors, "model-schema", f"{name}: {exc}", case)
        return
    if not evaluate(formula, model):
        add_error(errors, "invalid-model", f"{name} SAT model does not satisfy formula", case, independent_model=model_json(oracle))
    if outcome.get("model_valid") is not True:
        add_error(errors, "model-valid-flag", f"{name} model_valid is not true", case)


def verify(path: Path, shards: int, shard: int, full_dpll: bool, expect_bytes: bool) -> tuple[Mapping[str, Any], Json, list[Json]]:
    raw = path.read_bytes()
    report = json.loads(raw)
    if type(report) is not dict or type(report.get("cases")) is not list:
        raise ValueError("report must be an object containing a cases array")
    errors: list[Json] = []
    file_info = {"path": str(path), "byte_length": len(raw), "sha256": sha256(raw), "git_blob_sha1": git_blob(raw)}
    if expect_bytes:
        if file_info["sha256"] != FILE_SHA256:
            add_error(errors, "file-hash", "published file SHA-256 differs", expected=FILE_SHA256, actual=file_info["sha256"])
        if file_info["git_blob_sha1"] != GIT_BLOB_SHA1:
            add_error(errors, "git-blob", "published Git blob differs", expected=GIT_BLOB_SHA1, actual=file_info["git_blob_sha1"])
    if report.get("code_commit") != CODE:
        add_error(errors, "metadata", "code_commit differs", expected=CODE, actual=report.get("code_commit"))

    cases = report["cases"]
    expected_inputs = list(domain())
    if len(cases) != len(expected_inputs):
        add_error(errors, "case-count", "case array length differs", expected=len(expected_inputs), actual=len(cases))
    input_digest, outcome_digest = hashlib.sha256(), hashlib.sha256()
    counts = Counter()
    shard_records: list[Json] = []

    for index, ((variable_count, formula), case) in enumerate(zip(expected_inputs, cases, strict=False), 1):
        if type(case) is not dict:
            add_error(errors, "schema", f"case {index} is not an object")
            continue
        formula_json = [list(c) for c in formula]
        input_record = {"variable_count": variable_count, "formula": formula_json}
        input_line = cjson(input_record)
        case_id = sha256(input_line.encode())
        input_digest.update((input_line + "\n").encode())
        if case.get("case_number") != index or case.get("case_id") != case_id or case.get("variable_count") != variable_count or case.get("formula") != formula_json:
            add_error(errors, "input-order", "case input/order/id differs", case, expected_case_number=index, expected_case_id=case_id, expected_formula=formula_json)
        oracle = truth_model(formula)
        expected_status = "sat" if oracle is not None else "unsat"
        counts[expected_status] += 1
        check_outcome(case, "brute_force", formula, oracle, errors)
        check_outcome(case, "dpll", formula, oracle, errors)
        brute = case.get("brute_force")
        if oracle is not None and type(brute) is dict and brute.get("model") != model_json(oracle):
            add_error(errors, "brute-model-order", "brute-force first model differs", case, independent_model=model_json(oracle))
        selected = int(case_id, 16) % shards == shard
        if selected or full_dpll:
            independent = dpll_model(formula)
            dpll = case.get("dpll")
            expected_dpll = "sat" if independent is not None else "unsat"
            if type(dpll) is not dict or dpll.get("status") != expected_dpll or dpll.get("model") != model_json(independent):
                add_error(errors, "dpll", "independent DPLL outcome/model differs", case, independent_dpll={"status": expected_dpll, "model": model_json(independent)})
        expected_mismatch = (
            type(case.get("brute_force")) is not dict or type(case.get("dpll")) is not dict
            or case.get("brute_force", {}).get("status") != case.get("dpll", {}).get("status")
            or case.get("brute_force", {}).get("model_valid") is False
            or case.get("dpll", {}).get("model_valid") is False
        )
        if case.get("mismatch") is not expected_mismatch:
            add_error(errors, "mismatch-flag", "mismatch flag differs", case, expected=expected_mismatch)
        outcome_digest.update((cjson(case) + "\n").encode())
        if selected:
            shard_records.append({"case_number": index, "case_id": case_id, **input_record})

    computed_input, computed_outcome = input_digest.hexdigest(), outcome_digest.hexdigest()
    expected_counts = {"formula_count": len(cases), "sat_count": counts["sat"], "unsat_count": counts["unsat"], "mismatch_count": sum(type(c) is dict and c.get("mismatch") is True for c in cases)}
    for key, actual in expected_counts.items():
        if report.get(key) != actual:
            add_error(errors, "count", f"{key} differs", expected=actual, actual=report.get(key))
    if computed_input != report.get("input_sha256") or computed_input != INPUT_SHA256:
        add_error(errors, "input-digest", "input digest differs", computed=computed_input, reported=report.get("input_sha256"), bound=INPUT_SHA256)
    if computed_outcome != report.get("outcome_sha256") or computed_outcome != OUTCOME_SHA256:
        add_error(errors, "outcome-digest", "outcome digest differs", computed=computed_outcome, reported=report.get("outcome_sha256"), bound=OUTCOME_SHA256)
    flagged = [c for c in cases if type(c) is dict and c.get("mismatch") is True]
    if report.get("mismatches") != flagged:
        add_error(errors, "mismatch-list", "mismatches is not exactly the flagged cases")
    shard_payload = "".join(cjson(item) + "\n" for item in shard_records).encode()
    shard_summary = {
        "shard_count": shards, "shard_index": shard, "selection_rule": "int(case_id, 16) % shard_count",
        "case_count": len(shard_records), "sat_count": sum(truth_model(tuple(tuple(x) for x in r["formula"])) is not None for r in shard_records),
        "unsat_count": sum(truth_model(tuple(tuple(x) for x in r["formula"])) is None for r in shard_records),
        "input_sha256": sha256(shard_payload),
    }
    if shards == DEFAULT_SHARDS and shard == DEFAULT_SHARD:
        for key, value in DEFAULT_SHARD_SUMMARY.items():
            if shard_summary[key] != value:
                add_error(errors, "shard", f"default shard {key} differs", expected=value, actual=shard_summary[key])
    summary = {"file": file_info, "counts": expected_counts, "input_sha256": computed_input, "outcome_sha256": computed_outcome, "shard": shard_summary, "error_count": len(errors), "ok": not errors}
    return report, summary, errors


SEMANTIC_KEYS = ("schema_version", "experiment_id", "code_commit", "generator", "seed", "formula_count", "sat_count", "unsat_count", "mismatch_count", "input_sha256", "outcome_sha256", "finite_domain_statement", "performance_claim", "mismatches", "cases")


def compare(reference: Mapping[str, Any], replay: Mapping[str, Any], errors: list[Json]) -> None:
    for key in SEMANTIC_KEYS:
        if reference.get(key) != replay.get(key):
            add_error(errors, "cross-report", f"semantic field {key!r} differs", field=key)
    left = {c.get("case_id"): c for c in reference.get("cases", []) if type(c) is dict}
    right = {c.get("case_id"): c for c in replay.get("cases", []) if type(c) is dict}
    for case_id in sorted(set(left) | set(right)):
        if left.get(case_id) != right.get(case_id):
            add_error(errors, "cross-report-case", "complete case differs", left.get(case_id) or right.get(case_id), reference_case=left.get(case_id), replay_case=right.get(case_id))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--shards", type=int, default=DEFAULT_SHARDS)
    parser.add_argument("--shard", type=int)
    parser.add_argument("--full-dpll", action="store_true")
    parser.add_argument("--expect-published-bytes", action="store_true")
    parser.add_argument("--summary", type=Path, default=Path("independent-summary.json"))
    parser.add_argument("--mismatches", type=Path, default=Path("independent-mismatches.json"))
    args = parser.parse_args(argv)
    if args.shards <= 0:
        parser.error("--shards must be positive")
    shard = int(hashlib.sha256(EVIDENCE.encode()).hexdigest(), 16) % args.shards if args.shard is None else args.shard
    if not 0 <= shard < args.shards:
        parser.error("--shard must satisfy 0 <= shard < shards")
    try:
        reference, reference_summary, errors = verify(args.report, args.shards, shard, args.full_dpll, args.expect_published_bytes)
        output: Json = {"reference": reference_summary}
        if args.compare:
            replay, replay_summary, replay_errors = verify(args.compare, args.shards, shard, args.full_dpll, False)
            errors.extend(replay_errors)
            before = len(errors)
            compare(reference, replay, errors)
            output["replay"] = replay_summary
            output["semantic_comparison_ok"] = len(errors) == before
        output.update({"error_count": len(errors), "ok": not errors})
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(output, ensure_ascii=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    if errors:
        args.mismatches.parent.mkdir(parents=True, exist_ok=True)
        args.mismatches.write_text(json.dumps({"code_commit": CODE, "evidence_commit": EVIDENCE, "error_count": len(errors), "errors": errors}, ensure_ascii=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    else:
        args.mismatches.unlink(missing_ok=True)
    print(cjson(output))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
