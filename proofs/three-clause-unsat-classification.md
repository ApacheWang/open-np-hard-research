# Classification of unsatisfiable CNFs with at most three clauses

- Claim identifier: `three-clause-unsat-classification-v1`
- Primary status requested by this artifact: `proof-draft`
- Tracking issue: [#3](https://github.com/ApacheWang/open-np-hard-research/issues/3)
- Scope: arbitrary finite variable sets, at most three clauses
- Computational companion:
  [`experiments/three-clause-classification-v1/`](../experiments/three-clause-classification-v1/README.md)

The status records a complete proof attempt, not a certification of truth or a
claim of novelty. Promotion to `internally-checked` requires the reviews in
`GOVERNANCE.md`.

## Definitions and assumptions

A literal is written as a nonzero integer. The complement of a literal `a` is
`-a`, and its variable is `abs(a)`. A clause is a finite set of literals. A CNF
clause-set is a finite set of clauses.

Throughout the theorem, a formula `F` satisfies all of the following:

1. every clause is nonempty;
2. no variable occurs more than once in one clause, so neither repeated
   literals nor a complementary pair can occur in a clause;
3. clauses are distinct; and
4. `F` has at most three clauses.

These are the canonical clause-set assumptions used by the finite generator,
except that the theorem does **not** require a maximum clause width. Order of
clauses and order of literals are irrelevant.

A formula contains a core when the core is a subset of its clauses. Literals
`a` and `b` below are on distinct variables whenever both occur, meaning
`abs(a) != abs(b)`.

## Theorem

Under the assumptions above, `F` is unsatisfiable if and only if it contains a
core of at least one of these forms:

1. **Complementary units**

   ```text
   {{a}, {-a}}
   ```

2. **Two units and their falsifying binary clause**

   ```text
   {{a}, {b}, {-a, -b}}
   ```

3. **One unit and a complementary residual pair**

   ```text
   {{a}, {-a, b}, {-a, -b}}
   ```

## Lemma 1: two-clause case

A formula consisting of two nonempty, non-tautological clauses is
unsatisfiable if and only if the two clauses are complementary units.

### Proof

Take a uniformly random total assignment to all variables occurring in the two
clauses. A clause of width `k` is false with probability `2^-k`, because its
variables are distinct and it is non-tautological.

If clauses `C` and `D` are jointly unsatisfiable, every assignment falsifies at
least one of them. By the union bound,

```text
1 <= Pr[C is false] + Pr[D is false]
  = 2^(-|C|) + 2^(-|D|)
  <= 1.
```

Both inequalities must be equalities. Hence `|C| = |D| = 1`. Two unit clauses
are jointly unsatisfiable exactly when their literals are complements. The
reverse direction is immediate. ∎

## Lemma 2: a three-clause minimal core has a unit clause

Every minimally unsatisfiable formula with exactly three clauses under the
stated assumptions contains at least one unit clause.

### Proof

Suppose all three clauses have width at least two. Under a uniformly random
total assignment, the probability that at least one clause is false is at most

```text
3 * 2^-2 = 3/4
```

by the union bound. Therefore some assignment falsifies none of the clauses,
which satisfies the formula. This contradicts unsatisfiability. ∎

## Proof of the theorem

The reverse direction is direct:

- complementary units require both `a` and `-a` to be true;
- in the second core, the units make `-a` and `-b` false, so they falsify the
  binary clause; and
- in the third core, the unit `a` reduces the two binary clauses to `{b}` and
  `{-b}`.

Thus every formula containing one of the listed cores is unsatisfiable.

For the forward direction, let `F` be unsatisfiable. Because `F` is finite, it
contains an inclusion-minimal unsatisfiable subformula `G`. A single nonempty
clause is satisfiable, so `G` has two or three clauses.

If `G` has two clauses, Lemma 1 gives the complementary-unit core.

Assume now that `G` has three clauses. Minimality means that `G` cannot contain
complementary units, since those two clauses would already be unsatisfiable.
Lemma 2 gives at least one unit clause.

### Case A: at least two unit clauses

The unit literals are mutually consistent because complementary units are
absent. If all three clauses were units, assigning every unit literal true
would satisfy `G`. Hence exactly two clauses are units, say `{a}` and `{b}`,
where `a` and `b` use distinct variables.

Assign both units true. Since `G` is unsatisfiable, its third clause `C` must be
false under every extension of this partial assignment. If `C` contained a
literal other than `-a` or `-b`, that literal's variable could be assigned to
make it true, yielding a satisfying extension. Therefore

```text
C is a nonempty subset of {-a, -b}.
```

A singleton choice would be complementary to one of the unit clauses, which
was excluded by minimality. Consequently `C = {-a, -b}`, giving core 2.

### Case B: exactly one unit clause

Write the unit as `{a}` and set `a` true. Neither of the other clauses can
contain `a`: such a clause would be satisfied and disappear, leaving at most
one nonempty clause, which is satisfiable. Neither can be the unit `{-a}`, since
that would be a complementary pair.

Delete `-a` from either remaining clause when it occurs. The resulting two
clauses are nonempty, and their conjunction must be unsatisfiable under the
restriction `a = true`. Lemma 1 says the residual clauses are `{b}` and `{-b}`
for some variable distinct from `abs(a)`.

The two original clauses were not units, because `{a}` is the unique unit in
`G`. The only literal removed by the restriction was `-a`; therefore both
original clauses must contain it. They are exactly

```text
{-a, b} and {-a, -b},
```

giving core 3. This exhausts all cases. ∎

## Counting corollary for canonical width-at-most-three clauses

Fix `n` labelled variables. The number of nonempty canonical clauses of width
at most three is

```text
q(n) = sum_{k=1}^{min(3,n)} 2^k * C(n,k)
     = 2*n + 4*C(n,2) + 8*C(n,3).
```

Among formulas containing at most three distinct clauses:

- Formulas containing a complementary-unit pair: choose its variable in `n`
  ways, then use either no third clause or one of the other `q(n)-2` clauses.
  This contributes `n * (q(n)-1)`. No formula is counted twice because two
  different complementary-unit pairs require four unit clauses.
- Core 2: choose two variables and one sign for each unit. This contributes
  `4*C(n,2) = 2*n*(n-1)`.
- Core 3: choose the unit literal in `2*n` ways and the other variable in
  `n-1` ways. Both polarities of the other variable already occur, so there is
  no additional sign choice. This contributes `2*n*(n-1)`.

The three categories are disjoint: the latter two contain no complementary
unit pair, and they have different numbers of unit clauses. Therefore the
number of unsatisfiable formulas is

```text
u(n) = n * (q(n)-1) + 4*n*(n-1).
```

The total number of formulas is

```text
T(n) = sum_{j=0}^{min(3,q(n))} C(q(n),j),
```

and the satisfiable count is `T(n)-u(n)`.

For the variable counts recorded by `dpll-agreement-v1`:

| Declared variables | Canonical clauses | All formulas | UNSAT | SAT |
|---:|---:|---:|---:|---:|
| 0 | 0 | 1 | 0 | 1 |
| 1 | 2 | 4 | 1 | 3 |
| 2 | 8 | 93 | 22 | 71 |
| 3 | 26 | 2,952 | 99 | 2,853 |
| **Total** |  | **3,050** | **122** | **2,928** |

This derives the previously observed `122` UNSAT count without running either
repository solver.

## Algorithmic corollary

For a well-formed formula promised to contain at most three clauses, scanning
for the three patterns decides satisfiability in time linear in the encoded
input length. This is a fixed-clause-count result. It does not provide a
polynomial-time algorithm for unrestricted 3-SAT.

## Independent computational check

The companion verifier is standard-library-only and does not import project
solver, generator, or classifier code. It checks all canonical formulas for
declared variable counts `0..5`, a total of `413,071` formulas. It uses a truth
table oracle, validates each structural witness, compares every per-`n` count
with the closed form, and preserves every complete mismatch.

The recorded run found:

```text
SAT:                         411,924
UNSAT:                         1,147
complementary-unit-pair:         987
two-units-and-binary:             80
one-unit-and-two-binaries:        80
mismatches:                         0
```

Finite checking is supporting evidence only; the proof above carries the
unbounded-variable claim.

## Relation to prior work

Aharoni and Linial record the result commonly called **Tarsi's lemma**: a
minimally unsatisfiable clause-set has positive deficiency, so it has more
clauses than occurring variables. Applied here, a minimally unsatisfiable core
with at most three clauses can use at most two variables, after which a small
case classification is possible. The proof above is self-contained and instead
uses a probability union bound.

The minimal-unsatisfiability literature is much broader and includes structural
classifications by deficiency. This artifact claims neither that the theorem is
novel nor that it resolves those classification programmes.

Primary references:

- R. Aharoni and N. Linial, “Minimal non-two-colorable hypergraphs and minimal
  unsatisfiable formulas,” *Journal of Combinatorial Theory, Series A* 43(2),
  196–204, 1986. DOI: `10.1016/0097-3165(86)90060-9`.
- O. Kullmann and X. Zhao, “Parameters for minimal unsatisfiability:
  Smarandache primitive numbers and full clauses,” arXiv:`1505.02318`.

## Scope and known boundaries

- Empty clauses are excluded. With empty clauses allowed, `{}` is an immediate
  one-clause UNSAT core and must be added as a fourth pattern.
- Tautological clauses, repeated variables inside a clause, and duplicate
  clauses are outside the statement as written.
- The theorem bounds the number of clauses, not the number of variables.
- The counting corollary additionally bounds clause width by three to match the
  repository generator.
- No claim is made about unrestricted worst-case running time, NP-completeness,
  or P versus NP.

## Falsification and review checklist

A counterexample is any well-formed formula satisfying the assumptions that is
UNSAT without containing a listed core, or SAT while containing one. Preserve
its complete clauses and raw evaluations under `negative-results/`.

Reviewers should independently check:

1. the union-bound use in both lemmas;
2. the restriction argument in the exactly-one-unit case;
3. that the three count classes are disjoint and exhaustive;
4. edge cases `n=0` and `n=1`;
5. that the code implements the same assumptions as the theorem; and
6. the related-work assessment and absence of a novelty claim.

## Contribution and responsibility record

This initial proof artifact, counting derivation, and verifier were produced in
an AI-assisted research session requested by `ApacheWang`. No final theorem-
author or solver credit is assigned by this draft. An AI system cannot satisfy
the repository's requirement to approve a final proof version and accept
ongoing correction or withdrawal responsibility.

Before any transition to `internally-checked`, human contributors must record
the exact portions they independently verified, approve the versioned claim,
and accept responsibility in the contribution-responsibility ledger. The
absence of those approvals is an explicit blocking item, not an implied credit
assignment.
