# Unsatisfiable hitting clause-sets of deficiency three

## Status and attribution

Tracked by issue #9, this document integrates established results about
unsatisfiable hitting clause-sets. It does **not** claim the theorem `NV(3)=7`,
singular-Davis--Putnam confluence, or the construction below as new.

The repository contribution is a deterministic certificate API, exact arithmetic
checks, direct clause-deletion witnesses, regression tests, and an independent
finite exact-cover audit.

## Clause model

A clause is a finite set of nonzero signed integer literals. It may not contain
both signs of one variable or repeat a variable. A clause-set is a finite set of
distinct clauses. For a clause-set `F`, write

```text
n(F) = number of occurring variables
c(F) = number of clauses
delta(F) = c(F) - n(F)
```

Two clauses **hit** when they contain complementary literals. `F` is hitting
when every pair of distinct clauses hits.

## Exact dyadic weight

A clause `C` is falsified on exactly the fraction

```text
2^(-|C|)
```

of all assignments to the variables of `F`. If `F` is hitting, the sets of
assignments falsifying its clauses are pairwise disjoint: an assignment cannot
falsify two clauses that contain complementary literals. Consequently

```text
weight(F) = sum(C in F) 2^(-|C|) <= 1.
```

The clause-set is unsatisfiable exactly when these disjoint falsifying subcubes
cover the whole assignment cube, equivalently when `weight(F) = 1`.

The implementation evaluates this sum with `fractions.Fraction`; no
floating-point comparison is used.

## Direct minimality witnesses

Every unsatisfiable hitting clause-set is minimally unsatisfiable. To witness
this directly for a removed clause `C`, assign every literal of `C` false and
set all other variables deterministically to false. Any other clause `D` hits
`C`, so `D` contains the complement of a now-false literal from `C` and is
satisfied. The certificate records and verifies this assignment for every
original clause.

## Singular Davis--Putnam reduction

Let literal `x` occur in exactly one main clause

```text
M = {x} union A
```

and let the clauses containing its complement be

```text
S_i = {-x} union B_i.
```

A strict singular DP step removes `M` and every `S_i`, and inserts the
resolvents

```text
R_i = A union B_i.
```

The checker rejects a step if a resolvent is tautological, if two resolvents
coincide, if a resolvent contracts an untouched clause, if the eliminated
variable remains, or if the clause count and variable count do not each fall by
exactly one. It then independently rechecks:

- preserved deficiency;
- the hitting property; and
- exact weight one.

Satisfiability equivalence of one accepted step follows by the standard reverse
extension argument. Given a model of the reduced formula, set `x` false when
`A` is already true. Otherwise every resolvent forces its corresponding `B_i`,
so set `x` true. Thus every recorded step is checked as a sound structural
reduction, not accepted merely because its endpoint looks familiar.

## Literature-backed constant kernel

Kullmann and Zhao show that singular DP reduction takes an unsatisfiable hitting
clause-set to a nonsingular normal form while preserving deficiency. For
nonsingular unsatisfiable hitting clause-sets of deficiency three, their
Corollary 56 proves

```text
NV(3) = 7.
```

Therefore the terminal normal form has at most seven variables and, because its
deficiency is three, at most ten clauses. Completeness of the repository
recognizer for the promised class depends on these published results. Soundness
of any accepted input as an unsatisfiable hitting clause-set is independently
established by the exact hitting and weight checks above.

## Tight seven-variable kernel

The generated positive corpus starts from the published family `K_m`. Let

```text
F3 = {
  {1,2,3}, {-1,-2,-3}, {-1,2}, {-2,3}, {-3,1}
}.
```

Take a disjoint copy on variables `4,5,6` and a new variable `7`. The tight
kernel `K2` consists of adding `7` to every clause of the first copy and `-7` to
every clause of the second copy:

```text
{
  {1,2,3,7}, {-1,-2,-3,7}, {-1,2,7}, {-2,3,7}, {-3,1,7},
  {4,5,6,-7}, {-4,-5,-6,-7}, {-4,5,-7}, {-5,6,-7}, {-6,4,-7}
}.
```

It has seven variables, ten clauses, deficiency three, exact weight one, and no
singular variable. Replacing a clause `C` by `C union {v}` and
`C union {-v}` for a fresh variable `v` gives an inverse singular extension.
The independent experiment applies up to 24 such extensions and checks two
opposite deterministic reduction orders.

## Certificate contents

An accepted `uhit-delta-three-sdp-v1` report records:

- the canonical original formula and SHA-256 digest;
- exact deficiency, hitting status, and dyadic weight;
- every selected singular literal, main and side clauses, resolvents, before and
  after hashes, counts, deficiency, hitting status, and exact weight;
- the nonsingular terminal kernel and the seven-variable/ten-clause bounds; and
- a checked satisfying assignment after deleting every original clause.

The verifier fully recomputes the report and requires byte-for-byte equality of
the structured data, so changes to a trace, terminal kernel, count, hash, or
witness are rejected.

## Independent finite audit

The standard-library-only experiment does not import project code. It regards a
clause as the subcube of assignments that falsify it and uses exact-cover search
to enumerate every labelled unsatisfiable hitting clause-set of deficiency three
on actual variable sets of size three and four. It then:

- checks first-candidate and last-candidate singular-DP orders;
- validates every direct deletion witness;
- identifies nonsingular inputs; and
- quotients them under all signed variable permutations.

The omission of the empty clause from candidate generation is exact for this
domain: an empty clause covers the whole cube and cannot hit any second clause,
whereas deficiency three requires more than one clause.

The recorded finite counts are evidence and regression targets, not a proof of
the arbitrary-size bound.

## Complexity and scope

For a supplied formula, pairwise hitting verification, exact-weight evaluation,
trace construction, and trace verification are polynomial in the explicit
input and certificate sizes. At most one variable is eliminated per trace step.

This is a certified constant-kernel result for the promised class
`UHIT_delta=3`. Hitting satisfiability is already decidable by the exact weight
calculation. The result does not classify all minimally unsatisfiable formulas
of deficiency three, decide unrestricted 3-SAT, change NP-completeness, or imply
anything about P versus NP.

## Primary sources

1. O. Kullmann and X. Zhao, “On Davis--Putnam reductions for minimally
   unsatisfiable clause-sets,” *Theoretical Computer Science* 492, 2013,
   70--87. DOI `10.1016/j.tcs.2013.04.020`; corrected extended report
   `arXiv:1202.2600v5`.
2. O. Kullmann and X. Zhao, “Unsatisfiable hitting clause-sets with three more
   clauses than variables,” 2016, `arXiv:1604.01288`, especially Lemma 4 and
   Corollary 56.
