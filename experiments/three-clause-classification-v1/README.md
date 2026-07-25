# Three-clause UNSAT classification v1

This experiment independently checks the proof attempt in
[`proofs/three-clause-unsat-classification.md`](../../proofs/three-clause-unsat-classification.md)
and the research task in [issue #3](https://github.com/ApacheWang/open-np-hard-research/issues/3).

The theorem concerns any finite variable set but at most three clauses. This
experiment checks a finite canonical width-at-most-three family for declared
variable counts `0..5`.

## Independent design

`verify.py` uses only the Python standard library. It does not import
`open_np_research`, the project generator, either project solver, or the project
structural classifier.

For every formula it:

1. generates the clauses and formula independently;
2. computes a truth-table result using integer bit masks;
3. computes one of the three structural witnesses, or no witness;
4. verifies that every witness is a subformula and is itself UNSAT;
5. compares structural classification with the truth-table status;
6. hashes every input and full outcome in deterministic canonical JSON; and
7. retains the complete formula, oracle model, witness, and reason for every
   mismatch.

It also compares the enumerated counts with the closed forms

```text
q(n) = 2*n + 4*C(n,2) + 8*C(n,3)
u(n) = n*(q(n)-1) + 4*n*(n-1).
```

## Replay

From the repository root:

```sh
python experiments/three-clause-classification-v1/verify.py \
  --max-variables 5 \
  --output experiments/three-clause-classification-v1/replayed-results.json
```

A successful run exits zero. Any case-level or aggregate-count discrepancy is
written in full under `mismatches` and causes a nonzero exit.

## Recorded result

The committed `results.json` was generated with:

```text
Python:   3.13.5 (GCC 14.2.0)
Platform: Linux 6.12.13 x86_64, glibc 2.41
Seed:     none; enumeration is deterministic
```

Summary:

| Declared variables | Clauses | Formulas | SAT | UNSAT | Pair | 2 units + binary | 1 unit + 2 binaries |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| 1 | 2 | 4 | 3 | 1 | 1 | 0 | 0 |
| 2 | 8 | 93 | 71 | 22 | 14 | 4 | 4 |
| 3 | 26 | 2,952 | 2,853 | 99 | 75 | 12 | 12 |
| 4 | 64 | 43,745 | 43,445 | 300 | 252 | 24 | 24 |
| 5 | 130 | 366,276 | 365,551 | 725 | 645 | 40 | 40 |
| **Total** |  | **413,071** | **411,924** | **1,147** | **987** | **80** | **80** |

No mismatch was found.

Deterministic domain and outcome hashes:

```text
input_sha256   = 054ccb97cc7766acf53839fe69eaf8fd11a13e4e106744c16f1b86a86cfb3dd7
outcome_sha256 = 6885a9fcc8a017b698d23d6a636aeee1897cae8f8f68726c65f3594ba78da12e
```

Recorded file hash:

```text
results.json SHA-256 = e64e68df93169f8b6abd696b7d5467a8d428f27b9851a97b5bd406f6cf8a4dd7
```

The final file SHA includes environment, executable path, command path, and
creation time, so a replay on another environment is not expected to reproduce
that final-file hash. The input and outcome hashes are the platform-independent
semantic comparison points.

## Interpretation

The `0..5` run is a finite falsification attempt and regression artifact. It is
not the proof of the unbounded-variable statement; the separate mathematical
argument supplies that claim. Conversely, the proof does not make this
independent implementation trusted without review.

The result is restricted to formulas promised to have at most three clauses.
It does not change the NP-completeness of unrestricted 3-SAT and does not imply
anything about P versus NP.

## Discrepancy handling

Do not replace or average away a mismatch. Preserve:

- declared variable count;
- complete formula;
- truth-table status and first model;
- structural witness or its absence;
- witness-validity result;
- exact command and environment; and
- input, outcome, and file hashes.

A confirmed counterexample belongs under `negative-results/` and must be linked
to issue #3.
