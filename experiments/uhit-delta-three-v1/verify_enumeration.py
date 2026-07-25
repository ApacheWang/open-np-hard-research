"""Independent exact-cover enumeration and signed-isomorphism quotienting."""
from __future__ import annotations

import hashlib
import itertools
from collections import Counter
from dataclasses import dataclass

from verify_common import (
    Clause,
    Formula,
    canonical_formula,
    canonical_json,
    independent_certificate,
    literal_counts,
    literal_key,
    normalize_formula,
    variables,
)


@dataclass(frozen=True)
class Candidate:
    clause: Clause
    cover: int
    variable_mask: int


def _clause_cover(clause: Clause, n: int) -> int:
    cover = 0
    for assignment in range(1 << n):
        falsified = True
        for literal in clause:
            value = bool(assignment & (1 << (abs(literal) - 1)))
            if value == (literal > 0):
                falsified = False
                break
        if falsified:
            cover |= 1 << assignment
    return cover


def candidates(n: int) -> tuple[Candidate, ...]:
    result: list[Candidate] = []
    for states in itertools.product((-1, 0, 1), repeat=n):
        if all(state == 0 for state in states):
            continue
        clause = frozenset((index + 1) * state for index, state in enumerate(states) if state)
        variable_mask = sum(1 << index for index, state in enumerate(states) if state)
        result.append(Candidate(clause, _clause_cover(clause, n), variable_mask))
    result.sort(key=lambda item: tuple(literal_key(literal) for literal in sorted(item.clause, key=literal_key)))
    return tuple(result)


def enumerate_labelled_uhits(n: int) -> list[Formula]:
    """Enumerate every labelled exact subcube cover with ``n+3`` clauses."""
    candidate_list = candidates(n)
    target = (1 << (1 << n)) - 1
    clause_target = n + 3
    all_variables = (1 << n) - 1
    by_point: list[list[int]] = [[] for _ in range(1 << n)]
    for index, candidate in enumerate(candidate_list):
        for point in range(1 << n):
            if candidate.cover & (1 << point):
                by_point[point].append(index)

    covers: list[Formula] = []

    def visit(remaining: int, chosen: list[int], used_variables: int) -> None:
        slots = clause_target - len(chosen)
        remaining_points = remaining.bit_count()
        if slots == 0:
            if remaining == 0 and used_variables == all_variables:
                covers.append(frozenset(candidate_list[index].clause for index in chosen))
            return
        if remaining == 0 or remaining_points < slots:
            return
        # Every nonempty clause falsifies at most half of the cube.
        if remaining_points > slots * (1 << (n - 1)):
            return
        point = (remaining & -remaining).bit_length() - 1
        for index in by_point[point]:
            candidate = candidate_list[index]
            if candidate.cover & remaining != candidate.cover:
                continue
            visit(
                remaining ^ candidate.cover,
                [*chosen, index],
                used_variables | candidate.variable_mask,
            )

    visit(target, [], 0)
    covers.sort(key=formula_code)
    return covers


def is_nonsingular(formula: Formula) -> bool:
    counts = literal_counts(formula)
    return all(counts[variable] >= 2 and counts[-variable] >= 2 for variable in variables(formula))


def formula_code(formula: Formula) -> tuple[tuple[int, ...], ...]:
    encoded_clauses: list[tuple[int, ...]] = []
    for clause in formula:
        encoded_clauses.append(
            tuple(sorted((2 * (abs(literal) - 1) + int(literal < 0) for literal in clause)))
        )
    return tuple(sorted(encoded_clauses))


def transform_formula(formula: Formula, permutation: tuple[int, ...], flips: tuple[int, ...]) -> Formula:
    transformed: list[list[int]] = []
    for clause in formula:
        new_clause: list[int] = []
        for literal in clause:
            old_index = abs(literal) - 1
            sign = 1 if literal > 0 else -1
            new_clause.append(sign * flips[old_index] * permutation[old_index])
        transformed.append(new_clause)
    return normalize_formula(transformed)


def signed_canonical(formula: Formula, n: int) -> tuple[tuple[int, ...], ...]:
    best: tuple[tuple[int, ...], ...] | None = None
    for permutation in itertools.permutations(range(1, n + 1)):
        for flips in itertools.product((-1, 1), repeat=n):
            code = formula_code(transform_formula(formula, permutation, flips))
            if best is None or code < best:
                best = code
    if best is None:
        raise AssertionError("signed canonicalisation received no transformations")
    return best


def decode_formula_code(code: tuple[tuple[int, ...], ...]) -> list[list[int]]:
    return [
        [-(item // 2 + 1) if item % 2 else item // 2 + 1 for item in clause]
        for clause in code
    ]


def audit_labelled_domain(n: int) -> dict[str, object]:
    formulas = enumerate_labelled_uhits(n)
    input_digest = hashlib.sha256()
    outcome_digest = hashlib.sha256()
    mismatches: list[dict[str, object]] = []
    nonsingular: list[Formula] = []

    for case_number, formula in enumerate(formulas, start=1):
        input_record = {"case_number": case_number, "formula": canonical_formula(formula)}
        input_digest.update((canonical_json(input_record) + "\n").encode("utf-8"))
        first = independent_certificate(formula, reduction_order="first")
        last = independent_certificate(formula, reduction_order="last")
        non_singular = is_nonsingular(formula)
        if non_singular:
            nonsingular.append(formula)
        outcome = {
            **input_record,
            "nonsingular": non_singular,
            "first_accepted": first.get("accepted"),
            "last_accepted": last.get("accepted"),
            "first_kernel": first.get("kernel"),
            "last_kernel": last.get("kernel"),
        }
        outcome_digest.update((canonical_json(outcome) + "\n").encode("utf-8"))
        first_kernel = first.get("kernel", {})
        last_kernel = last.get("kernel", {})
        if (
            first.get("accepted") is not True
            or last.get("accepted") is not True
            or first_kernel.get("formula_sha256") != last_kernel.get("formula_sha256")
            or first.get("deletion_witnesses_valid") is not True
            or last.get("deletion_witnesses_valid") is not True
        ):
            mismatches.append({**outcome, "first": first, "last": last})

    orbit_counts: Counter[tuple[tuple[int, ...], ...]] = Counter(
        signed_canonical(formula, n) for formula in nonsingular
    )
    orbit_records = [
        {
            "representative": decode_formula_code(code),
            "labelled_count": orbit_counts[code],
            "representative_sha256": hashlib.sha256(canonical_json(decode_formula_code(code)).encode("utf-8")).hexdigest(),
        }
        for code in sorted(orbit_counts)
    ]
    representative_digest = hashlib.sha256()
    for record in orbit_records:
        representative_digest.update((canonical_json(record) + "\n").encode("utf-8"))

    return {
        "variable_count": n,
        "clause_count": n + 3,
        "labelled_count": len(formulas),
        "nonsingular_count": len(nonsingular),
        "signed_orbit_count": len(orbit_records),
        "orbits": orbit_records,
        "input_sha256": input_digest.hexdigest(),
        "outcome_sha256": outcome_digest.hexdigest(),
        "representatives_sha256": representative_digest.hexdigest(),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }
