#!/usr/bin/env python3
"""Independent standard-library check for the at-most-three-clause theorem."""
from __future__ import annotations

import argparse, hashlib, itertools, json, os, platform, sys, tempfile
from collections import Counter
from datetime import datetime, timezone
from math import comb
from pathlib import Path

SCHEMA_VERSION = 1
EXPERIMENT_ID = "three-clause-classification-v1"


def canonical_json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def literal_key(literal):
    return abs(literal), literal < 0


def ordered_clause(clause):
    return tuple(sorted(clause, key=literal_key))


def ordered_formula(clauses):
    return tuple(sorted((ordered_clause(c) for c in clauses), key=lambda c: tuple(map(literal_key, c))))


def formula_data(formula):
    return [list(clause) for clause in formula]


def canonical_clauses(n):
    out = []
    for width in range(1, min(3, n) + 1):
        for selected in itertools.combinations(range(1, n + 1), width):
            for bits in range(1 << width):
                out.append(tuple(v if bits & (1 << i) else -v for i, v in enumerate(selected)))
    return tuple(out)


def iter_formulas(n):
    clauses = canonical_clauses(n)
    for size in range(min(3, len(clauses)) + 1):
        yield from itertools.combinations(clauses, size)


def variables(formula):
    return tuple(sorted({abs(x) for c in formula for x in c}))


def assignment(vs, mask):
    return {v: bool(mask & (1 << i)) for i, v in enumerate(vs)}


def evaluates_true(formula, model):
    return all(any(model[abs(x)] == (x > 0) for x in clause) for clause in formula)


def truth_table_solve(formula):
    vs = variables(formula)
    for mask in range(1 << len(vs)):
        model = assignment(vs, mask)
        if evaluates_true(formula, model):
            return model
    return None


def model_data(model):
    return None if model is None else {str(v): model[v] for v in sorted(model)}


def structural_witness(formula):
    units = {next(iter(c)): c for c in map(frozenset, formula) if len(c) == 1}
    opposite = sorted({abs(x) for x in units if -x in units})
    if opposite:
        v = opposite[0]
        core = ordered_formula(((-v,), (v,)))
        return {"kind": "complementary-unit-pair", "core": formula_data(core)}
    if len(formula) != 3:
        return None
    unit_literals = [c[0] for c in formula if len(c) == 1]
    larger = [frozenset(c) for c in formula if len(c) > 1]
    if len(unit_literals) == 2 and len(larger) == 1:
        a, b = unit_literals
        if abs(a) != abs(b) and larger[0] == frozenset((-a, -b)):
            core = ordered_formula(((a,), (b,), tuple(larger[0])))
            return {"kind": "two-units-and-binary", "core": formula_data(core)}
    if len(unit_literals) == 1 and len(larger) == 2:
        a, residuals = unit_literals[0], []
        for clause in larger:
            if len(clause) != 2 or -a not in clause:
                break
            residual = clause - {-a}
            if len(residual) != 1:
                break
            residuals.append(next(iter(residual)))
        if len(residuals) == 2 and residuals[0] == -residuals[1] and abs(residuals[0]) != abs(a):
            core = ordered_formula(((a,), (-a, residuals[0]), (-a, residuals[1])))
            return {"kind": "one-unit-and-two-binaries", "core": formula_data(core)}
    return None


def witness_formula(witness):
    return tuple(tuple(int(x) for x in clause) for clause in witness["core"])


def witness_is_valid(formula, witness):
    original = {frozenset(c) for c in formula}
    core = witness_formula(witness)
    return {frozenset(c) for c in core}.issubset(original) and truth_table_solve(core) is None


def canonical_clause_count(n):
    return sum(2**k * comb(n, k) for k in range(1, min(3, n) + 1))


def predicted_counts(n):
    q = canonical_clause_count(n)
    total = sum(comb(q, k) for k in range(min(3, q) + 1))
    pair = n * (q - 1)
    two = one = 2 * n * (n - 1)
    unsat = pair + two + one
    return {"clause_count": q, "formula_count": total, "sat_count": total - unsat,
            "unsat_count": unsat, "complementary-unit-pair": pair,
            "two-units-and-binary": two, "one-unit-and-two-binaries": one}


def executable_sha256():
    try:
        return hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()
    except OSError:
        return None


def environment_record():
    keys = ("PYTHONHASHSEED", "PYTHONUTF8", "LC_ALL", "LANG", "TZ")
    return {"python": sys.version, "python_implementation": platform.python_implementation(),
            "python_executable": sys.executable, "python_executable_sha256": executable_sha256(),
            "platform": platform.platform(), "machine": platform.machine(),
            "processor": platform.processor(), "environment": {k: os.environ.get(k) for k in keys},
            "runtime_dependencies": []}


def add_mismatch(items, reason, n, formula=None, model=None, witness=None, details=None):
    record = {"reason": reason, "declared_variable_count": n}
    if formula is not None:
        record.update(formula=formula_data(formula), oracle={"status": "unsat" if model is None else "sat",
                                                             "model": model_data(model)},
                      classification=witness)
    if details is not None:
        record["details"] = dict(details)
    items.append(record)


def run(max_variables, command_argv):
    if max_variables < 0:
        raise ValueError("max_variables must be nonnegative")
    input_digest, outcome_digest = hashlib.sha256(), hashlib.sha256()
    mismatches, per_n, kinds = [], [], Counter()
    total = sat = unsat = case_number = 0
    for n in range(max_variables + 1):
        counts, n_total = Counter(), 0
        n_sat = n_unsat = 0
        for formula in iter_formulas(n):
            case_number += 1; n_total += 1; total += 1
            input_record = {"declared_variable_count": n, "formula": formula_data(formula)}
            input_line = canonical_json(input_record)
            input_digest.update((input_line + "\n").encode())
            case_id = hashlib.sha256(input_line.encode()).hexdigest()
            model = truth_table_solve(formula)
            oracle_unsat = model is None
            witness = structural_witness(formula)
            classified_unsat = witness is not None
            if oracle_unsat: n_unsat += 1; unsat += 1
            else: n_sat += 1; sat += 1
            if witness:
                counts[witness["kind"]] += 1; kinds[witness["kind"]] += 1
            valid = witness is None or witness_is_valid(formula, witness)
            matches = oracle_unsat == classified_unsat and valid
            outcome = {"case_number": case_number, "case_id": case_id, **input_record,
                       "oracle": {"status": "unsat" if oracle_unsat else "sat", "model": model_data(model)},
                       "classification": witness, "witness_valid": valid, "matches": matches}
            outcome_digest.update((canonical_json(outcome) + "\n").encode())
            if oracle_unsat != classified_unsat:
                add_mismatch(mismatches, "status disagreement", n, formula, model, witness)
            elif not valid:
                add_mismatch(mismatches, "invalid structural witness", n, formula, model, witness)
        actual = {"clause_count": len(canonical_clauses(n)), "formula_count": n_total,
                  "sat_count": n_sat, "unsat_count": n_unsat,
                  "complementary-unit-pair": counts["complementary-unit-pair"],
                  "two-units-and-binary": counts["two-units-and-binary"],
                  "one-unit-and-two-binaries": counts["one-unit-and-two-binaries"]}
        predicted = predicted_counts(n)
        if actual != predicted:
            add_mismatch(mismatches, "closed-form count disagreement", n,
                         details={"actual": actual, "predicted": predicted})
        per_n.append({"variable_count": n, **actual, "predicted": predicted})
    return {"schema_version": SCHEMA_VERSION, "experiment_id": EXPERIMENT_ID,
            "claim_issue": 3, "claim_status": "proof-draft",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "command_argv": list(command_argv), "environment": environment_record(),
            "domain": {"declared_variable_counts": [0, max_variables], "maximum_clause_width": 3,
                       "maximum_formula_clause_count": 3, "nonempty_clauses": True,
                       "distinct_variables_per_clause": True, "tautologies": False,
                       "duplicate_clauses": False, "seed": None},
            "formula_count": total, "sat_count": sat, "unsat_count": unsat,
            "classification_counts": {k: kinds[k] for k in
                ("complementary-unit-pair", "two-units-and-binary", "one-unit-and-two-binaries")},
            "mismatch_count": len(mismatches), "input_sha256": input_digest.hexdigest(),
            "outcome_sha256": outcome_digest.hexdigest(), "per_variable_count": per_n,
            "mismatches": mismatches,
            "scope_statement": "This is a finite computational check of a separately stated proof draft. It does not prove unrestricted 3-SAT tractability or imply P equals NP."}


def atomic_write_json(path, value):
    rendered = json.dumps(value, ensure_ascii=True, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent,
                                         prefix=".three-clause-", suffix=".tmp", delete=False) as temp:
            temp_path = Path(temp.name); temp.write(rendered); temp.flush(); os.fsync(temp.fileno())
        temp_path.replace(path)
    except BaseException:
        if temp_path is not None: temp_path.unlink(missing_ok=True)
        raise


def parser():
    p = argparse.ArgumentParser(description="Check the three-clause theorem with an independent truth-table oracle.")
    p.add_argument("--max-variables", type=int, default=5)
    p.add_argument("--output", type=Path, required=True)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    raw_argv = list(sys.argv if argv is None else [sys.argv[0], *argv])
    try:
        report = run(args.max_variables, [sys.executable, *raw_argv])
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr); return 2
    atomic_write_json(args.output, report)
    output_sha = hashlib.sha256(args.output.read_bytes()).hexdigest()
    summary = {k: report[k] for k in ("formula_count", "sat_count", "unsat_count", "mismatch_count",
                                      "input_sha256", "outcome_sha256")}
    summary.update(output_sha256=output_sha, output=args.output.as_posix())
    print(canonical_json(summary))
    return 1 if report["mismatch_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
