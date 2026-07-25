# UHIT deficiency-three kernel verification v1

This experiment supports issue #9 and the literature-backed structural
integration in
[`foundations/uhit-deficiency-three.md`](../../foundations/uhit-deficiency-three.md).
The independent implementations import no project code.

## Independent design

The verification stack is deliberately split across two representations and two
languages:

- `verify_common.py`: formula representation, exact dyadic weight, hitting
  checks, deletion witnesses, singular DP, independent certificates, and the
  tight `K2` construction;
- `verify_enumeration.py`: complete labelled exact-cover generation for three
  and four variables and signed-variable isomorphism quotienting;
- `kernel_census.cpp`: a C++20 exact-subcube-cover search over every admissible
  nonsingular width profile for three through seven variables;
- `verify_kernel_census.py`: standard-library-only compilation, replay,
  representative validation, independent signed canonicalisation, exhaustive
  automorphism counting, orbit--stabiliser labelled totals, and cross-checks
  against the labelled Python search and `K2`; and
- `verify.py`: deterministic orchestration, recorded-artifact comparison,
  generated positive cases, invalid and tampered cases, hashes, environment
  capture, and mismatch retention.

Every mismatch preserves the complete formula, profile, raw counts,
representatives, reduction outcomes, terminal kernels, and trace data.

## Complete labelled exact-cover domains

A clause is represented independently as the subcube of assignments that
falsify it. Exact-cover search enumerates every partition of the Boolean cube
into `n+3` distinct clause subcubes, then requires all `n` variable labels to
occur. This is equivalent to enumerating every labelled unsatisfiable hitting
clause-set of deficiency three for the recorded `n`.

| Actual variables | Clauses | Labelled UHITs | Nonsingular | Signed-permutation orbits | Mismatches |
|---:|---:|---:|---:|---:|---:|
| 3 | 6 | 42 | 42 | 3 | 0 |
| 4 | 7 | 4,952 | 1,592 | 10 | 0 |

Every one of the 4,994 labelled formulas was checked with both the first and
last singular literal under the fixed literal order. The terminal kernel hashes
agreed, and every clause-deletion witness was valid.

### Domain hashes

```text
n=3 input_sha256            = a119b317cfa6d5c98bfdfb6b0d61c4d101aa394ea7c987a9366000f3f66e3a89
n=3 outcome_sha256          = e8c332a7f7156395c1a6c3e3b62aaea14bd1a7089f540b955eb69a5531268d44
n=3 representatives_sha256  = 9284ac3253804c19650144ae5d3ad897ff2336dfea68292a4ac026e4bd499a19

n=4 input_sha256            = 1f386891f9b3281999f4d791ee7d5b11ea6ae09beb894d08761aae2c8e4f1d4e
n=4 outcome_sha256          = a99d94ef3943072fabd3f2a2345baa43362dd01816dcda42ae171d45beb89542
n=4 representatives_sha256  = ea7beca760766f224d5e3d06d502fd976177c2bfb644c5419b4a8d03f1fd18d8
```

## Complete nonsingular kernel census

For a nonsingular UHIT, every literal occurs at least twice. Therefore every
clause has width at least two and the total number of literal occurrences is at
least `4n`. Together with

```text
m = n + 3
sum(C in F) 2^(-|C|) = 1
```

these conditions give a finite list of admissible sorted width profiles. The
C++20 search enumerates every exact subcube cover in every such profile. One
minimum-width clause is fixed to the positive literals `1..w`; this loses no
isomorphism class because any minimum-width clause can be mapped to that anchor
by a signed variable permutation.

The column `Anchor-normalized` is **not** a labelled count. It counts distinct
formulas after fixing the anchor, before the final signed-isomorphism quotient.
For each representative, the Python verifier independently enumerates the full
signed-variable group of order `2^n n!`, counts the stabilising automorphisms,
and applies orbit--stabiliser to recover the number of fully labelled formulas.

| Variables | Clauses | Admissible profiles | Anchor-normalized | Signed-isomorphism classes | Labelled nonsingular kernels |
|---:|---:|---:|---:|---:|---:|
| 3 | 6 | 1 | 7 | 3 | 42 |
| 4 | 7 | 3 | 123 | 10 | 1,592 |
| 5 | 8 | 6 | 215 | 9 | 3,790 |
| 6 | 9 | 11 | 426 | 4 | 11,200 |
| 7 | 10 | 21 | 192 | 1 | 8,960 |
| **Total** |  | **42** | **963** | **27** | **25,584** |

For `n=3,4`, the orbit--stabiliser totals `42` and `1,592` exactly match the
separate complete labelled exact-cover search. This is an internal
cross-representation check: the C++ search supplies one representative per
orbit, while the Python labelled search discovers every formula directly.

The nonempty profile contributions to the labelled catalogue are:

| Variables | Width profile | Labelled kernels |
|---:|---|---:|
| 3 | `[2,2,3,3,3,3]` | 42 |
| 4 | `[2,2,2,4,4,4,4]` | 56 |
| 4 | `[2,2,3,3,3,4,4]` | 1,248 |
| 4 | `[2,3,3,3,3,3,3]` | 288 |
| 5 | `[2,2,2,3,5,5,5,5]` | 160 |
| 5 | `[2,2,2,4,4,4,5,5]` | 320 |
| 5 | `[2,2,3,3,3,4,5,5]` | 640 |
| 5 | `[2,2,3,3,4,4,4,4]` | 2,400 |
| 5 | `[3,3,3,3,3,3,3,3]` | 270 |
| 6 | `[2,2,2,3,5,5,5,6,6]` | 2,560 |
| 6 | `[2,2,3,3,4,4,4,5,5]` | 7,680 |
| 6 | `[3,3,3,3,3,3,3,4,4]` | 960 |
| 7 | `[3,3,3,3,3,3,4,4,4,4]` | 8,960 |

The automorphism-order distributions, written `order: number of classes`, are:

```text
n=3  {2:1, 4:1, 8:1}
n=4  {1:1, 2:5, 4:2, 12:1, 16:1}
n=5  {4:2, 6:1, 12:1, 16:3, 24:1, 128:1}
n=6  {12:2, 18:1, 48:1}
n=7  {72:1}
```

The counts of isomorphism classes, `3, 10, 9, 4, 1`, agree with the independently
published RUH catalogue of Peitl and Szeider. At seven variables, twenty of the
twenty-one admissible profiles are empty. The only nonempty profile is

```text
[3,3,3,3,3,3,4,4,4,4]
```

and all 192 anchor-normalized solutions belong to one signed-isomorphism class.
The unique representative has automorphism group order `72`, so its labelled
orbit has size

```text
2^7 * 7! / 72 = 8,960.
```

An independent Python canonicalisation verifies that this class is exactly the
tight `K2` construction.

The Python verifier also reconstructs all width profiles independently, checks
every one of the 27 representatives for hitting, exact weight, deficiency,
nonsingularity, zero-step certification, and deletion witnesses, and confirms
that the C++ representatives for `n=3,4` exactly equal the orbits obtained from
the separate complete labelled Python search.

```text
C++ source SHA-256             = bd39af4abd753fc06dc114125323b1a998427c2ffa3e75f91793da5cb030426b
Recorded census SHA-256        = bdb6cf51a231bc97353678bde2679fe20f32dd40f4264e7111086a2a8312b3f8
Width-profile SHA-256          = 68ece108a9d0772037ef744d5493e6a043986d18118be433fe904817cc487d92
Representative-catalog SHA-256 = 0450a0cc7f931111ad078919a887f882e4de6bfbb67f031ba36ae31a8b336dbb
Census semantic SHA-256        = b8e3e31ac3f55533e17c01b49cd1e39785165a97ed64a0fcd5b18f6aabc4574b
```

### Standalone census replay

```sh
python experiments/uhit-delta-three-v1/verify_kernel_census.py \
  --output experiments/uhit-delta-three-v1/replayed-kernel-census.json
```

The replay requires a C++20 compiler available as `c++`. Compilation uses
`-O3 -std=c++20 -Wall -Wextra -pedantic`; any warning or unexpected compiler
output is treated as a failure.

## Generated arbitrary-size positive corpus

The verifier constructs the tight seven-variable, ten-clause `K2` kernel from
two copies of the published `F3` formula. For each case it repeatedly replaces a
chosen clause `C` by

```text
C union {v}
C union {-v}
```

for a fresh variable `v`. This is an inverse strict singular extension.

The recorded corpus contains 1,000 deterministic cases with between one and 24
extensions:

```text
case_count              = 1000
maximum_variable_count  = 31
maximum_clause_count    = 34
mismatch_count          = 0
tight_kernel_sha256     = ab58e2421c81589201394dc7a031d72ffbc386a0913e68a465e09da2c89c2db1
generated_sha256        = 1a7e52b51492a0271a28653b12d090f2e2667623b62897befd2b7d4517b8e9af
```

Both opposite deterministic reduction orders return the original `K2` kernel
for every case.

## Negative and tampered cases

Seven deterministic checks cover:

- wrong deficiency;
- a non-hitting formula;
- a hitting but incomplete subcube cover with weight below one;
- a valid independent certificate;
- a changed trace hash;
- a changed terminal-kernel count; and
- a malformed zero literal.

All seven produced their expected outcomes.

```text
negative_sha256 = 01b4bbf09b3bf7b7e8ec85fcbd06d8b866fb4979a5e7a1ebeeb45c366a24209f
```

## Full replay

From the repository root:

```sh
python experiments/uhit-delta-three-v1/verify.py \
  --max-variable 4 \
  --generated-count 1000 \
  --seed 20260725 \
  --max-extensions 24 \
  --output experiments/uhit-delta-three-v1/replayed-results.json
```

The full replay recompiles and reruns the kernel census, compares it with the
committed artifact, and exits nonzero on any mismatch or failed negative check.

## Recorded semantic values

```text
mismatch_count       = 0
semantic_sha256      = 40136c60b1a5f4405dfb449e6df6bd8445bc2391b5e6c2c276a011dea0e6c284
results.json SHA256  = 38808bf3f9c03221cd1ffe0e7ff86bcd4e00459d80fb5447d630184cd5dd548a
```

The final file hashes include timestamps, executable paths, command arguments,
compiler paths, and environment. Cross-platform replays should compare the
semantic and component hashes rather than expecting byte-identical result
files.

The semantic hashes are independent of Python hash randomisation.

## Interpretation

The finite enumeration, kernel catalogue, and generated corpus are
falsification attempts and regression artifacts. The arbitrary-size
seven-variable kernel bound is the published theorem `NV(3)=7`; it is not
inferred from these computations. The `3,10,9,4,1` orbit sequence is an
independent reproduction of an existing published catalogue. The exact
labelled totals and automorphism distributions are finite computational outputs
of this verifier, not claims about unrestricted SAT and not novelty claims for
the underlying structural theorem.

This track is restricted to unsatisfiable hitting clause-sets of deficiency
three. It is not an algorithm for unrestricted 3-SAT, not a classification of
all minimally unsatisfiable deficiency-three formulas, and not evidence for a
P-versus-NP conclusion.
