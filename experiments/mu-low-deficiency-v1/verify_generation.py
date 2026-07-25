"""Independent canonical and inverse-sDP corpus generation."""
from __future__ import annotations

import hashlib
import itertools
import random
from pathlib import Path

from verify_common import Clause, Formula, canonical_clause, deficiency


def canonical_clauses(max_variable: int) -> tuple[Clause, ...]:
    clauses: list[Clause] = [frozenset()]
    for width in range(1, min(3, max_variable) + 1):
        for selected in itertools.combinations(range(1, max_variable + 1), width):
            for signs in itertools.product((-1, 1), repeat=width):
                clauses.append(frozenset(variable * sign for variable, sign in zip(selected, signs, strict=True)))
    return tuple(clauses)


def inverse_sdp_extension(formula: Formula, variable: int, rng: random.Random) -> Formula:
    ordered = sorted(formula, key=lambda clause: tuple(canonical_clause(clause)))
    count = rng.randint(1, min(len(ordered), 4))
    selected = rng.sample(ordered, count)
    common = set.intersection(*(set(clause) for clause in selected)) if selected else set()
    common_list = sorted(common, key=lambda literal: (abs(literal), literal < 0))
    prefix_size = rng.randint(0, len(common_list))
    prefix = set(rng.sample(common_list, prefix_size)) if prefix_size else set()
    positive_main = rng.choice((True, False))
    main_literal = variable if positive_main else -variable
    side_literal = -main_literal
    result = set(formula) - set(selected)
    result.add(frozenset(prefix | {main_literal}))
    for clause in selected:
        result.add(frozenset((set(clause) - prefix) | {side_literal}))
    extended = frozenset(result)
    if deficiency(extended) != deficiency(formula):
        raise AssertionError("inverse extension changed deficiency")
    return extended


def base_cycle(n: int) -> Formula:
    positive = frozenset(range(1, n + 1))
    negative = frozenset(-variable for variable in range(1, n + 1))
    links = {
        frozenset((-variable, variable % n + 1))
        for variable in range(1, n + 1)
    }
    return frozenset({positive, negative, *links})


def build_generated_cases(seed: int, count: int) -> list[Formula]:
    rng = random.Random(seed)
    cases: list[Formula] = []
    for index in range(count):
        if index % 2 == 0:
            formula = frozenset({frozenset()})
            next_variable = 1
        else:
            base_n = rng.randint(2, 6)
            formula = base_cycle(base_n)
            next_variable = base_n + 1
        extension_count = rng.randint(1, 18)
        for _ in range(extension_count):
            formula = inverse_sdp_extension(formula, next_variable, rng)
            next_variable += 1
        cases.append(formula)
    return cases


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()
