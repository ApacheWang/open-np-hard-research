from __future__ import annotations

from itertools import combinations, product

from open_np_research.mu_low_deficiency import (
    deficiency,
    normalize_formula,
    recognize_minimally_unsatisfiable_low_deficiency,
)


def _clauses() -> tuple[tuple[int, ...], ...]:
    result: list[tuple[int, ...]] = []
    for width in range(1, 4):
        for selected in combinations((1, 2, 3), width):
            for signs in product((-1, 1), repeat=width):
                result.append(
                    tuple(
                        variable * sign
                        for variable, sign in zip(selected, signs, strict=True)
                    )
                )
    return tuple(result)


def _satisfiable(formula: tuple[tuple[int, ...], ...]) -> bool:
    variables = sorted(
        {abs(literal) for clause in formula for literal in clause}
    )
    for values in product((False, True), repeat=len(variables)):
        assignment = dict(zip(variables, values, strict=True))
        if all(
            any(assignment[abs(literal)] == (literal > 0) for literal in clause)
            for clause in formula
        ):
            return True
    return False


def _minimally_unsatisfiable(formula: tuple[tuple[int, ...], ...]) -> bool:
    if _satisfiable(formula):
        return False
    return all(
        _satisfiable(formula[:index] + formula[index + 1 :])
        for index in range(len(formula))
    )


def test_project_classifier_matches_exhaustive_truth_table_domain() -> None:
    clauses = _clauses()
    checked = 0
    minimally_unsat = 0
    accepted = 0
    for clause_count in range(6):
        for selected in combinations(clauses, clause_count):
            formula = normalize_formula(selected)
            if deficiency(formula) not in (1, 2):
                continue
            oracle = _minimally_unsatisfiable(formula)
            report = recognize_minimally_unsatisfiable_low_deficiency(
                formula,
                include_deletion_witnesses=False,
            )
            checked += 1
            minimally_unsat += int(oracle)
            accepted += int(bool(report["accepted"]))
            assert bool(report["accepted"]) == oracle, formula

    assert checked == 80_733
    assert minimally_unsat == 538
    assert accepted == 538
