# Classification of unsatisfiable CNFs with at most four clauses

- Claim identifier: `four-clause-unsat-classification-v1`
- Primary status requested by this artifact: `proof-draft`
- Tracking issue: [#5](https://github.com/ApacheWang/open-np-hard-research/issues/5)
- Dependency: [`three-clause-unsat-classification-v1`](three-clause-unsat-classification.md)
- Computational companion:
  [`experiments/four-clause-classification-v1/`](../experiments/four-clause-classification-v1/README.md)
- Scope: arbitrary finite variable sets, at most four clauses

The status records a complete proof attempt, not a certification of truth or a
claim of novelty. Promotion to `internally-checked` requires the independent
reviews and responsibility record specified in `GOVERNANCE.md`.

## Definitions and assumptions

A literal is written as a nonzero integer. The complement of a literal `a` is
`-a`, and its variable is `abs(a)`. A clause is a finite set of literals, and a
CNF clause-set is a finite set of clauses.

Throughout the theorem, a formula `F` satisfies all of the following:

1. every clause is nonempty;
2. no variable occurs more than once in one clause, so a clause contains
   neither repeated literals nor a complementary pair;
3. clauses are distinct; and
4. `F` contains at most four clauses.

There is **no clause-width bound** in the theorem. The proof will imply that
every inclusion-minimal UNSAT core under these assumptions and with at most
four clauses nevertheless has width at most three.

A formula is **minimally unsatisfiable** when it is UNSAT and deleting any one
of its clauses makes it SAT. A formula `F` **contains** a core `G` when every
clause of `G` is a clause of `F`.

For a literal `a`, restriction by `a=true`, written here as `F|a`, removes every
clause containing `a`, deletes `-a` from every remaining clause, and keeps all
other literals.

## Previously classified cores

The dependency proof classifies every UNSAT formula with at most three clauses
under the same assumptions. Such a formula contains one of:

```text
P1(a)   = {{a}, {-a}}
P2(a,b) = {{a}, {b}, {-a, -b}}
P3(a,b) = {{a}, {-a, b}, {-a, -b}}
```

where `a` and `b` are literals on distinct variables when both occur.

The minimally UNSAT three-clause cores are exactly `P2` and `P3`. `P1` has only
two clauses.

## New four-clause constructions

### Unit lift

Let `H = {D1,D2,D3}` be a minimally UNSAT three-clause core of type `P2` or
`P3`. Let `a` be a literal on a variable absent from `H`. Choose a nonempty
index set `I` contained in `{1,2,3}` and define

```text
Ci = Di union {-a}   when i is in I,
Ci = Di              when i is not in I.
```

The resulting **unit lift** is

```text
L(a,H,I) = {{a}, C1, C2, C3}.
```

Freshness of `a` preserves the canonical clause assumptions. The requirement
that `I` is nonempty is essential.

### Binary square

For literals `a,b` on distinct variables, define

```text
S(a,b) = {
  { a,  b},
  { a, -b},
  {-a,  b},
  {-a, -b}
}.
```

### Binary cycle

For literals `a,b,c` on three distinct variables, define

```text
C(a,b,c) = {
  { a,  b},
  { a, -b},
  {-a,  c},
  {-a, -c}
}.
```

Changing the sign of `b` or `c` only swaps clauses within a pair. The notation
therefore describes a clause-set rather than an ordered tuple.

## Theorem

Under the stated assumptions, `F` is UNSAT if and only if it contains one of:

1. a previously classified core `P1`, `P2`, or `P3`;
2. a four-clause unit lift `L(a,H,I)`;
3. a binary square `S(a,b)`; or
4. a binary cycle `C(a,b,c)`.

Equivalently, every minimally UNSAT formula with exactly four clauses is either
a unit lift, a binary square, or a binary cycle.

## Lemma 1: every finite UNSAT formula contains a minimal core

Every finite UNSAT clause-set contains an inclusion-minimal UNSAT sub-clause-set.

### Proof

Start with the UNSAT formula and repeatedly delete a clause whenever the
remaining formula is still UNSAT. Finiteness makes the process terminate. The
remaining formula is UNSAT and every one-clause deletion is SAT. ∎

## Lemma 2: restriction of a minimal four-clause core at a unit

Let

```text
G = {{a}, C1, C2, C3}
```

be minimally UNSAT. Then:

1. no `Ci` contains `a`;
2. no `Ci` equals `{-a}`;
3. each residual clause `Di = Ci \ {-a}` is nonempty;
4. the three residual clauses are distinct;
5. `H = {D1,D2,D3}` is minimally UNSAT;
6. `H` is of type `P2` or `P3`; and
7. at least one `Ci` contains `-a`.

Consequently, `G` is a unit lift.

### Proof

Because `G` is UNSAT, its restriction under `a=true` is UNSAT.

Suppose some `Ci` contains `a`. That clause disappears under the restriction.
Then the proper subformula formed by `{a}` and the other two clauses is UNSAT:
assignments with `a=false` fail the unit, while assignments with `a=true` see
the same remaining restricted clauses as `G|a`. This contradicts minimality.
Thus no `Ci` contains `a`.

If some `Ci` were `{-a}`, then `{{a},{-a}}` would be an UNSAT proper
subformula. Hence no `Ci` equals `{-a}`, and every residual `Di` is nonempty.
Deleting `-a` cannot create a repeated variable or a tautology inside a
residual clause.

Suppose two residual clauses were equal, say `Di = Dj`. Under `a=true`, one of
the duplicates is semantically redundant. Deleting `Ci` from `G` would still
leave an UNSAT formula: `a=false` fails `{a}`, and `a=true` leaves the same
restricted clause-set after duplicate removal. This again contradicts
minimality. Therefore the residual clauses are distinct.

The restriction is exactly `H={D1,D2,D3}`, so `H` is UNSAT. If a proper subset
of `H` were UNSAT, then `{a}` together with the corresponding original clauses
would be an UNSAT proper subset of `G`, by the same two-value argument for `a`.
Thus `H` is minimally UNSAT.

The three-clause classification now applies. A minimally UNSAT three-clause
formula cannot contain the two-clause core `P1`; therefore `H` is `P2` or `P3`.
Finally, if none of the `Ci` contained `-a`, then `G\{{a}}` would equal the
UNSAT formula `H`, contradicting minimality. At least one clause is lifted, so
`G=L(a,H,I)` for a nonempty `I`. ∎

## Lemma 3: every unit lift is minimally UNSAT

Every `L(a,H,I)` constructed above is minimally UNSAT.

### Proof

If `a=false`, the unit `{a}` is false. If `a=true`, the three other clauses
reduce exactly to `H`, which is UNSAT. Thus the lift is UNSAT.

Delete one lifted or unlifted clause `Ci`. Set `a=true`. The remaining clauses
reduce to `H\{Di}`, which is SAT because `H` is minimally UNSAT. Hence deleting
any `Ci` makes the lift SAT.

Delete the unit `{a}`. Set `a=false`. Every clause indexed by the nonempty set
`I` is then satisfied by `-a`. The unlifted clauses form the proper subset
`{Di : i not in I}` of `H`, which is SAT by minimality of `H`. Extend such a
model with `a=false`. Therefore deleting the unit also makes the formula SAT. ∎

## Lemma 4: a unit-free minimal four-clause core is a binary cover

Let `G={C1,C2,C3,C4}` be minimally UNSAT and contain no unit clause. Then every
`Ci` has width two, and for every pair `Ci,Cj` there is a literal `x` with
`x in Ci` and `-x in Cj`.

### Proof

Take a uniformly random total assignment to all variables occurring in `G`.
For each clause `Ci`, let `Ei` be the event that `Ci` is false. Because clauses
are non-tautological and contain distinct variables,

```text
Pr[Ei] = 2^(-|Ci|).
```

There are no units, so every `|Ci|` is at least two and `Pr[Ei] <= 1/4`.
Unsatisfiability says every assignment falsifies at least one clause. Therefore

```text
1 = Pr[E1 union E2 union E3 union E4]
  <= sum_i Pr[Ei]
  <= 4 * (1/4)
  = 1.
```

Every inequality is an equality. In particular, every clause has width exactly
two.

Pointwise on the finite assignment space,

```text
1_(union Ei) <= sum_i 1_Ei.
```

The expectations are equal, and every assignment has positive probability, so
the two sides are equal on every assignment. No assignment can lie in two
falsification events; the events are pairwise disjoint.

Two non-tautological clauses have intersecting falsification events exactly
when their requirements for making every literal false are consistent. Those
requirements are inconsistent exactly when one clause contains a literal and
the other contains its complement. Hence every pair of clauses contains a
complementary literal pair. ∎

## Lemma 5: four pairwise-conflicting binary clauses have two forms

Let four distinct binary clauses conflict pairwise as in Lemma 4. Up to variable
renaming and sign changes, their clause-set is either a binary square or a
binary cycle.

### Proof

Choose one clause and write it as `{a,b}`. Each of the other three clauses must
contain `-a` or `-b`. By the pigeonhole principle, two of them contain the same
one; after swapping the names `a,b` if necessary, write them as

```text
{-a,c} and {-a,d}.
```

These two clauses must conflict with each other. They already contain the same
literal `-a`, so their second literals must be complementary. Write `d=-c`.
Thus three clauses are

```text
{a,b}, {-a,c}, {-a,-c}.
```

Let `D` be the fourth clause. To conflict with both `{-a,c}` and `{-a,-c}`,
`D` must contain `a`. Otherwise it would have to contain both `c` and `-c`,
which is forbidden. To also conflict with `{a,b}`, its other literal must be
`-b`. Hence `D={a,-b}`.

If `abs(c)=abs(b)`, these are all four sign combinations on two variables and
the formula is a binary square. If `abs(c)` is distinct from both
`abs(a)` and `abs(b)`, the formula is a binary cycle. No other case is possible
because `c` cannot use the variable of `a` inside a clause already containing
`-a`. ∎

## Lemma 6: the binary square and cycle are minimally UNSAT

Every binary square and binary cycle is minimally UNSAT.

### Proof

Each binary clause is false on exactly one quarter of the assignments to the
variables it mentions. Every pair of clauses contains complementary literals,
so their falsification events are pairwise disjoint. Four disjoint events of
probability `1/4` cover the whole assignment space, proving UNSAT.

After deleting any clause, the union of the remaining falsification events has
probability `3/4`, so at least one assignment falsifies none of them. The
remaining formula is SAT. ∎

## Proof of the theorem

The listed cores are UNSAT by the three-clause theorem, Lemma 3, and Lemma 6.
Any formula containing one of them is therefore UNSAT.

Conversely, let `F` be UNSAT. By Lemma 1 it contains a minimally UNSAT core `G`.
A nonempty single clause is SAT, so `G` has at least two clauses. If `G` has at
most three clauses, the previous classification gives `P1`, `P2`, or `P3`.
Assume `G` has four clauses.

If `G` has a unit clause, Lemma 2 makes it a unit lift. If it has no unit,
Lemmas 4 and 5 make it a binary square or cycle. These cases are exhaustive.
∎

## Corollary 1: a promised linear-time decision procedure

For a well-formed input promised to contain at most four clauses, scanning for
the listed structures decides satisfiability in time linear in the encoded
input length.

This is a fixed-clause-count result. It is not a polynomial-time algorithm for
unrestricted 3-SAT: the promise bounds the number of clauses by the constant
four.

## Corollary 2: exact number of minimal four-clause cores

Now additionally restrict clauses to width at most three and fix `n` labelled
variables. The exact number of minimally UNSAT formulas containing exactly four
clauses is

```text
m4(n) = C(n,2) + 242*C(n,3).
```

### Binary covers

For every two-variable set there is exactly one binary square, contributing
`C(n,2)`.

For every three-variable set there are six binary cycles. Choose the unique
variable occurring in all four clauses in three ways, then choose which of the
two remaining variables occurs with its positive side in two ways. Literal
sign choices on a peripheral variable do not change the clause-set because
both polarities occur. This contributes `6*C(n,3)`.

### Unit lifts on a fixed three-variable set

A unit lift uses exactly three variables: the two variables of its residual
three-clause core and the fresh unit variable. On one fixed labelled
three-variable set, classify lifts by the number of unit clauses in the final
formula.

**Exactly three units.** Choose the sign of each unit. The fourth clause is the
clause of their three complements. This gives

```text
2^3 = 8.
```

**Exactly two units.** Choose the two unit variables and their signs in
`C(3,2)*2^2 = 12` ways. Let the remaining variable be `c`. The other clauses
have forms

```text
{c} union S, {-c} union T,
```

where `S,T` are nonempty subsets of the two complementary unit literals. For
minimality, `S union T` must contain both complementary unit literals. There
are seven ordered pairs `(S,T)` with that property, giving

```text
12 * 7 = 84.
```

**Exactly one unit.** Choose its variable and sign in `3*2=6` ways. A residual
core of type `P2` has four signed forms on the other two labelled variables.
Its two residual units must be lifted, while its binary clause may or may not
be lifted, giving `4*2` lifts per chosen unit. A residual core of type `P3` also
has four signed forms. Its unique residual unit must be lifted, while its two
binary clauses may be lifted independently, giving `4*4` lifts per chosen
unit. Thus

```text
6 * (4*2 + 4*4) = 144.
```

The total number of unit lifts on a fixed variable triple is therefore

```text
8 + 84 + 144 = 236.
```

Adding the six binary cycles gives `242` three-variable cores, proving the
formula.

For the independently certified values:

| `n` | predicted `m4(n)` | enumerated |
|---:|---:|---:|
| 0 | 0 | 0 |
| 1 | 0 | 0 |
| 2 | 1 | 1 |
| 3 | 245 | 245 |
| 4 | 974 | 974 |

## Signed-permutation certificate on three variables

The computational companion independently quotients the 245 labelled cores on
three declared variables by all `2^3 * 3! = 48` signed variable permutations.
It obtains eleven orbits. The table gives a canonical integer representative
and its labelled orbit size.

| Kind | Orbit size | Representative |
|---|---:|---|
| unit lift | 24 | `{{1},{-1,-3},{2},{-2,3}}` |
| unit lift | 24 | `{{1},{-1,-3},{2,3},{-2,3}}` |
| unit lift | 24 | `{{1},{-1,-2},{-1,-3},{2,3}}` |
| unit lift | 48 | `{{1},{-1,-2,-3},{-1,3},{2}}` |
| unit lift | 48 | `{{1},{-1,-2,-3},{-1,3},{2,-3}}` |
| unit lift | 8 | `{{1},{-1,-2,-3},{2},{3}}` |
| unit lift | 12 | `{{1},{-1,-2,3},{-1,-2,-3},{2}}` |
| unit lift | 24 | `{{1},{-1,2},{-1,-2,-3},{-1,3}}` |
| unit lift | 24 | `{{1},{-1,2},{-1,-2,3},{-1,-2,-3}}` |
| binary cycle | 6 | `{{1,-3},{-1,-3},{2,3},{-2,3}}` |
| binary square | 3 | `{{1,2},{1,-2},{-1,2},{-1,-2}}` |

The orbit sizes sum to `245`. The canonical representative list has SHA-256

```text
7d1c531d91085bd65c080297882aafcaab935c2841fd5e652e63be5f87afbcbd
```

This certificate is supporting finite evidence and a compact review aid; it is
not used as a substitute for the general proof.

## Independent computational check

The standard-library-only companion verifier does not import the project
solver, project generator, three-clause classifier, or four-clause classifier.
It independently:

1. generates every canonical width-at-most-three formula with at most four
   clauses for declared variable counts `0..4`;
2. evaluates every formula with a bit-mask truth-table oracle;
3. reconstructs the structural witness;
4. checks that every witness is a subformula and is independently UNSAT;
5. checks `m4(n) = C(n,2)+242*C(n,3)` for every enumerated `n`;
6. constructs the 245-core, eleven-orbit signed-permutation certificate; and
7. preserves every complete mismatch.

The recorded run covers:

```text
formulas: 697,191
SAT:      683,817
UNSAT:     13,374
mismatch:       0
```

The finite experiment is a falsification attempt and regression artifact. The
proof above, rather than the finite run, carries the arbitrary-variable claim.

## Relation to prior work

Minimal unsatisfiability is commonly studied through the deficiency
`number_of_clauses - number_of_variables`. The result known as Tarsi's lemma
states that a minimally UNSAT clause-set has positive deficiency. Applied here,
it already bounds a four-clause minimal core to at most three occurring
variables. The proof above is self-contained and obtains the same restriction
through unit restriction and the probability union bound.

The no-unit binary cases are unsatisfiable **hitting clause-sets**: every clause
pair clashes, and their falsifying subcubes partition the Boolean cube. This
terminology and a substantially broader theory appear in work on minimally
unsatisfiable and hitting clause-sets. The present artifact claims neither that
its small-case classification is novel nor that it resolves those broader
classification programs. A complete novelty assessment remains a review task.

Primary references:

- R. Aharoni and N. Linial, “Minimal non-two-colorable hypergraphs and minimal
  unsatisfiable formulas,” *Journal of Combinatorial Theory, Series A* 43(2),
  196–204, 1986. DOI: `10.1016/0097-3165(86)90060-9`.
- O. Kullmann and X. Zhao, “Parameters for minimal unsatisfiability:
  Smarandache primitive numbers and full clauses,” arXiv:`1505.02318`.
- O. Kullmann, “Minimal unsatisfiability and deficiency: recent developments,”
  arXiv:`1610.08575`.

## Scope and known boundaries

- Empty clauses are excluded. If they are allowed, `{}` is an immediate
  one-clause UNSAT core and must be added as another pattern.
- Tautological clauses, repeated variables inside a clause, and duplicate
  clauses are outside the theorem as stated.
- The theorem bounds the number of clauses, not the number of variables.
- The counting and exhaustive experiment additionally bound clause width by
  three to match the repository generator.
- No claim is made about unrestricted worst-case running time, NP-completeness,
  or P versus NP.

## Falsification and review checklist

A counterexample is any well-formed formula under the assumptions that is UNSAT
without containing a listed core, or SAT while containing one. Preserve its
complete clauses, raw solver outcomes, structural witness, and normalization
transform under `negative-results/`.

Reviewers should independently check:

1. the duplicate-residual and minimality arguments in Lemma 2;
2. the deletion-of-unit model in Lemma 3;
3. the equality case of the probability union bound in Lemma 4;
4. the equivalence between disjoint falsification events and complementary
   clause conflict;
5. the forced fourth clause and the square/cycle split in Lemma 5;
6. the `84` and `144` unit-lift counts without double counting;
7. the signed-permutation certificate and representative hash; and
8. that code and proof enforce the same canonical assumptions.

## Contribution and responsibility record

This initial proof artifact, structural classifier, counting derivation, and
independent verifier were produced in an AI-assisted research session requested
by `ApacheWang`. No final theorem-author, solver, or novelty credit is assigned
by this draft. An AI system cannot satisfy the repository requirement to
approve a final proof version and accept continuing correction or withdrawal
responsibility.

Before transition to `internally-checked`, human contributors must record the
exact portions they independently verified, approve the versioned claim, and
accept responsibility in the contribution-responsibility ledger. Their absence
is an explicit blocking item rather than an implied credit assignment.
