# Roadmap

This roadmap favors durable, reproducible foundations over premature broad
claims.

## Milestone 1: Reproducible 3-SAT Baseline

Define the accepted 3-SAT input model; provide a small trusted verifier and
reference solvers; and record repeatable small-instance experiments with their
commands, versions, provenance, and finite-domain limits.

## Milestone 2: Literature and Known-Barrier Map

Curate primary and authoritative sources, known algorithms, reductions, and
proof barriers. Connect each research direction to relevant prior work and
document open limitations.

## Milestone 3: Reviewed Hypothesis and Counterexample Pipeline

Use structured hypotheses, explicit falsification conditions, counterexample
searches, reviewable proof dependencies, and preserved negative results so
that objections and revisions remain public.

The first bounded structural proof track is
[the classification of unsatisfiable CNFs with at most three clauses](proofs/three-clause-unsat-classification.md),
tracked in [issue #3](https://github.com/ApacheWang/open-np-hard-research/issues/3)
and paired with an independent exhaustive falsification attempt over 413,071
canonical formulas. Its fixed-clause scope must not be generalized to
unrestricted 3-SAT.

The next stacked track extends that classification to
[at most four clauses](proofs/four-clause-unsat-classification.md), tracked in
[issue #5](https://github.com/ApacheWang/open-np-hard-research/issues/5). Its
independent verifier checks 697,191 canonical formulas and a signed-permutation
certificate for all minimal four-clause cores on three variables. This remains
a fixed-clause-count result, not progress toward an unrestricted polynomial-time
3-SAT algorithm without additional general theorems.
