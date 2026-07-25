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

The first arbitrary-size structural integration is the
[deficiency-one and deficiency-two minimal-unsatisfiability normal-form track](foundations/minimal-unsat-low-deficiency.md),
tracked by [issue #7](https://github.com/ApacheWang/open-np-hard-research/issues/7).
It supplies certified singular-Davis--Putnam traces and independent evidence,
while attributing the underlying classification theorems to their published
sources. This low-deficiency result must not be generalized to unrestricted
SAT.

The next promised-class integration is the
[deficiency-three unsatisfiable-hitting constant-kernel track](foundations/uhit-deficiency-three.md),
tracked by [issue #9](https://github.com/ApacheWang/open-np-hard-research/issues/9).
It certifies singular-DP reduction to a nonsingular kernel of at most seven
variables and ten clauses using the published theorem `NV(3)=7`, exact dyadic
weight checks, and a complete finite census of every nonsingular kernel allowed
by the bound. The census reproduces the published `3,10,9,4,1`
signed-isomorphism counts for three through seven variables and independently
uses automorphism groups to recover 25,584 fully labelled nonsingular kernels.
This is a result about the restricted hitting class, not unrestricted SAT.

## Milestone 3: Reviewed Hypothesis and Counterexample Pipeline

Use structured hypotheses, explicit falsification conditions, counterexample
searches, reviewable proof dependencies, and preserved negative results so
that objections and revisions remain public.
