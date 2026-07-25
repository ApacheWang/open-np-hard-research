# Minimal unsatisfiability at deficiency one and two

## Status and attribution

Tracked by issue #7, this document integrates established results; it does **not** claim a new
classification theorem.

For a finite clause-set `F`, write

```text
n(F) = number of variables occurring in F
c(F) = number of clauses in F
delta(F) = c(F) - n(F)
```

A clause-set is **minimally unsatisfiable** (MU) when it is unsatisfiable and
removing any one clause makes it satisfiable. The fact that every MU has
positive deficiency originates with Aharoni and Linial. The deficiency-one
classification is due to Davydov, Davydova, and Kleine Buening. The
non-singular deficiency-two classification is due to Kleine Buening. The
singular-Davis--Putnam preservation and confluence results used here are due to
Kullmann and Zhao.

The repository contribution is a concrete, deterministic certificate format,
a checker with a self-contained soundness argument, deletion witnesses for
every clause, regression tests, and an independent finite falsification
attempt.

## Clause model

A clause is a finite set of nonzero signed integer literals. It may be empty,
but it may not contain the same variable twice or contain both signs of one
variable. A formula is a finite set of distinct clauses. The empty clause is
written `bottom = {}` and the singleton formula `{bottom}` is the terminal
normal form at deficiency one.

The public DIMACS parser elsewhere in this repository rejects empty input
clauses. This module is an in-memory structural API and permits the empty
clause because it is essential to the reduction certificate.

## Singular Davis--Putnam reduction

Let a literal `x` occur in exactly one clause

```text
M = {x} union A
```

and let the clauses containing its complement be

```text
S_i = {-x} union B_i,  i = 1,...,r,  r >= 1.
```

A strict singular DP step removes `M` and all `S_i`, and inserts the resolvents

```text
R_i = A union B_i.
```

The certificate checker requires all `R_i` to be non-tautological, pairwise
distinct, and different from every untouched clause. Consequently one clause
and one variable disappear, while deficiency is unchanged.

For minimally unsatisfiable inputs these side conditions are not optional
heuristics: singular DP reduction produces no tautological or contracted
resolvents and preserves both minimal unsatisfiability and deficiency.

## Literature normal forms

### Deficiency one

Every minimally unsatisfiable clause-set with `delta(F) = 1` can be reduced by
repeated strict singular DP steps to

```text
{bottom}.
```

Equivalently, there is no nontrivial non-singular MU normal form of deficiency
one.

This statement permits arbitrarily many variables, clauses, and literal
occurrences. It is therefore a genuine unbounded-size structural class, unlike
a result that fixes the total number of clauses.

### Deficiency two

For `n >= 2`, define the contradictory cycle `Cycle(n)` on literals
`v_1,...,v_n` by

```text
P_n = { v_1,  v_2, ...,  v_n}
N_n = {-v_1, -v_2, ..., -v_n}
C_i = {-v_i, v_(i+1)}                 (indices modulo n)

Cycle(n) = {P_n, N_n, C_1, ..., C_n}.
```

Every non-singular minimally unsatisfiable clause-set of deficiency two is
isomorphic to exactly one `Cycle(n)`. Moreover, complete singular DP reduction
of an arbitrary deficiency-two MU reaches an isomorphic contradictory cycle;
the number `n` of variables in that normal form is independent of the reduction
order.

For `n = 2`, `Cycle(2)` is precisely the four-clause binary square

```text
{{a,b}, {a,-b}, {-a,b}, {-a,-b}}.
```

## Soundness of the repository certificate

The checker does not accept a formula merely because a heuristic reduction
happened to stop at a familiar-looking object. Its soundness follows by reverse
induction.

### Lemma 1: one strict step preserves satisfiability in both directions

Let `G` be the result of the strict step above.

If an assignment satisfies the original formula, deleting the value of the
eliminated variable satisfies every resolvent and hence `G`.

Conversely, let an assignment `alpha` satisfy `G`.

- If `A` is true under `alpha`, make literal `x` false. Then `M` is true through
  `A`, while every side clause is true through `-x`.
- If `A` is false, every resolvent forces its corresponding `B_i` to be true.
  Make `x` true. Then `M` is true through `x`, and every side clause is true
  through `B_i`.

Thus the two formulas are satisfiability-equivalent.

### Lemma 2: reversing a strict step preserves minimality

Assume `G` is minimally unsatisfiable.

- For an untouched clause `D`, take a model of `G - {D}` and extend it by the
  rule in Lemma 1.
- To delete the main clause `M`, take a model of `G - {R_1}` and set `x` false.
  All side clauses are then immediately true.
- To delete side clause `S_i`, take a model of `G - {R_i}`. If `A` is true,
  set `x` false; otherwise set `x` true. Every remaining side clause is
  satisfied exactly as in Lemma 1.

Every single-clause deletion from the original formula is therefore
satisfiable. Lemma 1 supplies unsatisfiability, so the original formula is MU.

### Certificate theorem

A trace consisting solely of strict singular DP steps, ending at `{bottom}` for
deficiency one or at a verified contradictory cycle for deficiency two,
certifies that the starting formula is minimally unsatisfiable with the stated
deficiency.

The implementation additionally reconstructs an explicit satisfying assignment
for the deletion of **every** original clause. These assignments are checked
before a certificate is returned.

## Completeness dependency

Soundness of a supplied trace is established above. Completeness of the
recognizer--that every MU of deficiency one or two possesses such a trace--uses
the cited classification and confluence theorems. This dependency is explicit
so that software evidence is not confused with authorship of the underlying
mathematics.

## Relationship to the bounded-clause tracks

The fixed three- and four-clause investigations are special shadows of these
normal forms:

- all minimal three-clause UNSAT cores have deficiency one;
- the four-clause unit lifts and binary-cycle core have deficiency one;
- the four-clause binary square is `Cycle(2)` and has deficiency two.

Thus singular DP normal forms explain these families uniformly for arbitrary
clause counts. They do not classify deficiency three or higher.

## Complexity and scope

The checker performs at most one elimination per occurring variable. At every
stage there are at most the original number of clauses and each clause has at
most the current number of variables, so the explicit trace and its verification
are polynomial in the encoded input size.

This does not decide unrestricted SAT. Rejection means only that the input is
not certified as an MU of deficiency one or two; the rejected formula may be
satisfiable or may be an unsatisfiable formula outside the promised class.
Nothing here changes the NP-completeness of 3-SAT or implies a result about
P versus NP.

## Primary sources

1. R. Aharoni and N. Linial, "Minimal non-two-colorable hypergraphs and
   minimal unsatisfiable formulas," *Journal of Combinatorial Theory, Series A*
   43(2), 1986, 196--204. DOI: `10.1016/0097-3165(86)90060-9`.
2. G. Davydov, I. Davydova, and H. Kleine Buening, "An efficient algorithm
   for the minimal unsatisfiability problem for a subclass of CNF," *Annals of
   Mathematics and Artificial Intelligence* 23, 1998, 229--245.
   DOI: `10.1023/A:1018924526592`.
3. H. Kleine Buening, "On subclasses of minimal unsatisfiable formulas,"
   *Discrete Applied Mathematics* 107, 2000, 83--98.
   DOI: `10.1016/S0166-218X(00)00245-6`.
4. O. Kullmann and X. Zhao, "On Davis--Putnam reductions for minimally
   unsatisfiable clause-sets," *Theoretical Computer Science* 492, 2013,
   70--87. DOI: `10.1016/j.tcs.2013.04.020`; extended corrected report:
   `arXiv:1202.2600v5`.
5. H. Fleischner, O. Kullmann, and S. Szeider, "Polynomial-time recognition
   of minimal unsatisfiable formulas with fixed clause-variable difference,"
   *Theoretical Computer Science* 289(1), 2002, 503--516.
   DOI: `10.1016/S0304-3975(01)00337-1`.
