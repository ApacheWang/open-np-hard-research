"""Clause-deletion witness construction for strict singular-DP traces."""

from __future__ import annotations

from typing import Mapping

from .mu_low_deficiency_core import (
    Assignment,
    Clause,
    Formula,
    SingularDPStep,
    _literal_truth_to_variable,
    normalize_clause,
    satisfies,
    satisfies_clause,
    variables,
)

def _base_deletion_witnesses(
    formula: Formula,
    normal_form: Mapping[str, object],
) -> dict[Clause, Assignment]:
    kind = normal_form["kind"]
    if kind == "delta-1-empty-clause":
        return {(): {}}

    if kind != "delta-2-cycle":
        raise ValueError("unknown normal form")

    n = int(normal_form["variable_count"])
    cycle = tuple(int(literal) for literal in normal_form["cycle_literals"])
    if n == 2 and normal_form.get("special_case") == "all-four-binary-clauses":
        # Reorient the invariant four-clause square into F_2.
        a, b = cycle
        positive_full = normalize_clause((a, b))
        negative_full = normalize_clause((-a, -b))
        ordered_cycle = (a, b)
    else:
        positive_full = normalize_clause(normal_form["positive_full_clause"])
        negative_full = normalize_clause(normal_form["negative_full_clause"])
        ordered_cycle = cycle

    witnesses: dict[Clause, Assignment] = {}
    witnesses[positive_full] = {
        abs(literal): _literal_truth_to_variable(literal, False)
        for literal in ordered_cycle
    }
    witnesses[negative_full] = {
        abs(literal): _literal_truth_to_variable(literal, True)
        for literal in ordered_cycle
    }

    for index, source in enumerate(ordered_cycle):
        target = ordered_cycle[(index + 1) % n]
        removed = normalize_clause((-source, target))
        assignment: Assignment = {}
        # Follow the remaining directed path from target to source.  The first
        # vertex is false and every later vertex is true; all remaining
        # implications hold, while both full clauses are satisfied.
        path = [ordered_cycle[(index + offset) % n] for offset in range(1, n + 1)]
        for path_index, literal in enumerate(path):
            literal_truth = path_index != 0
            assignment[abs(literal)] = _literal_truth_to_variable(
                literal,
                literal_truth,
            )
        witnesses[removed] = assignment

    if set(witnesses) != set(formula):
        raise ValueError("normal-form witness construction did not cover clauses")
    return witnesses


def _extend_assignment(
    assignment: Mapping[int, bool],
    literal: int,
    literal_truth: bool,
) -> Assignment:
    result = dict(assignment)
    result[abs(literal)] = _literal_truth_to_variable(literal, literal_truth)
    return result


def _reverse_step_witnesses(
    before: Formula,
    after_witnesses: Mapping[Clause, Assignment],
    step: SingularDPStep,
) -> dict[Clause, Assignment]:
    main_remainder = normalize_clause(
        literal
        for literal in step.main_clause
        if literal != step.main_literal
    )
    resolver_for_side = dict(zip(step.side_clauses, step.resolvents, strict=True))
    witnesses: dict[Clause, Assignment] = {}

    for clause in step.untouched_clauses:
        assignment = after_witnesses[clause]
        main_remainder_true = satisfies_clause(main_remainder, assignment)
        witnesses[clause] = _extend_assignment(
            assignment,
            step.main_literal,
            not main_remainder_true,
        )

    first_resolvent = step.resolvents[0]
    witnesses[step.main_clause] = _extend_assignment(
        after_witnesses[first_resolvent],
        step.main_literal,
        False,
    )

    for side_clause, resolvent in resolver_for_side.items():
        assignment = after_witnesses[resolvent]
        main_remainder_true = satisfies_clause(main_remainder, assignment)
        witnesses[side_clause] = _extend_assignment(
            assignment,
            step.main_literal,
            not main_remainder_true,
        )

    if set(witnesses) != set(before):
        raise ValueError("reverse witness construction did not cover clauses")
    return witnesses


def _verify_deletion_witnesses(
    formula: Formula,
    witnesses: Mapping[Clause, Mapping[int, bool]],
) -> None:
    vars_ = set(variables(formula))
    if set(witnesses) != set(formula):
        raise ValueError("deletion witnesses do not cover every clause")
    for removed, assignment in witnesses.items():
        if any(type(variable) is not int or variable not in vars_ for variable in assignment):
            raise ValueError("witness assignment contains an invalid variable")
        if any(type(value) is not bool for value in assignment.values()):
            raise ValueError("witness assignment values must be Boolean")
        remaining = tuple(clause for clause in formula if clause != removed)
        if not satisfies(remaining, assignment):
            raise ValueError("deletion witness does not satisfy the remaining formula")
        if satisfies_clause(removed, assignment):
            raise ValueError("deletion witness unexpectedly satisfies the removed clause")


