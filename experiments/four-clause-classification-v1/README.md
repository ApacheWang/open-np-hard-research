# Four-clause UNSAT classification v1

This experiment independently checks the proof draft in
[`proofs/four-clause-unsat-classification.md`](../../proofs/four-clause-unsat-classification.md)
and the research task in [issue #5](https://github.com/ApacheWang/open-np-hard-research/issues/5).
It is stacked on the at-most-three-clause result tracked by issue #3.

The theorem permits any finite variable set but bounds the formula to at most
four nonempty, distinct, non-tautological clauses. This experiment additionally
bounds clause width by three and checks declared variable counts `0..4`.

## Independent design

`verify.py`, `verify_common.py`, and `verify_structure.py` use only the Python standard library. They do not import
`open_np_research`, either project solver, either project generator, or either
project structural classifier.

For every formula it:

1. generates the canonical clauses and formulas independently;
2. computes SAT/UNSAT with an integer bit-mask truth-table oracle;
3. reconstructs a structural witness from the theorem;
4. verifies that every witness is a subformula and independently UNSAT;
5. compares the witness classification with the oracle status;
6. detects every inclusion-minimal four-clause core;
7. checks the closed form
   `m4(n) = C(n,2) + 242*C(n,3)`;
8. quotients the three-variable cores under all signed variable permutations;
9. hashes every input and complete outcome in deterministic canonical JSON;
   and
10. retains every complete mismatch, raw oracle model, witness, and aggregate
    discrepancy.

## Replay

From the repository root:

```sh
python experiments/four-clause-classification-v1/verify.py \
  --max-variables 4 \
  --output experiments/four-clause-classification-v1/replayed-results.json
```

A successful run exits zero. Any case-level, count, witness, or orbit-certificate
discrepancy is written under `mismatches` and causes a nonzero exit.

## Recorded environment

The committed `results.json` records:

```text
Python:     3.13.5 (GCC 14.2.0)
Platform:   Linux 6.12.13 x86_64, glibc 2.41
Dependency: none outside the standard library
Seed:       none; enumeration is deterministic
```

## Recorded result

| Declared variables | Clauses | Formulas | SAT | UNSAT | Minimal 4-core |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 1 | 1 | 0 | 0 |
| 1 | 2 | 4 | 3 | 1 | 0 |
| 2 | 8 | 163 | 91 | 72 | 1 |
| 3 | 26 | 17,902 | 16,241 | 1,661 | 245 |
| 4 | 64 | 679,121 | 667,481 | 11,640 | 974 |
| **Total** |  | **697,191** | **683,817** | **13,374** | **1,220** |

Classification totals over the full domain:

| Witness kind | Count |
|---|---:|
| complementary unit pair | 8,754 |
| two units and binary | 1,720 |
| one unit and two binaries | 1,680 |
| unit lift | 1,180 |
| binary square | 10 |
| binary cycle | 30 |

No mismatch was found.

Deterministic semantic hashes:

```text
input_sha256   = 59c70c2c964c8f6b1ae346c565301ff337b8b7d4a14a3d118874082a3ec6f37a
outcome_sha256 = bcaacc8545652f62ef9c5cb3a09ccf5031bb866b00fa659cb850f00cf95743b9
```

Recorded file hash:

```text
results.json SHA-256 = b99f1ec571db34a4b82c0e1a5c3fe9606f00d60baa44e23092a132094cb3647d
```

The final file hash includes environment, executable path, command path, and
creation time. A replay on another environment is therefore expected to differ
at the file-byte level while matching the input and outcome hashes.

## Signed-permutation certificate

On three declared variables, the verifier finds exactly:

```text
labelled minimal four-clause cores: 245
signed-permutation orbits:          11
```

The canonical representative list is stored in `results.json` and hashes to:

```text
7d1c531d91085bd65c080297882aafcaab935c2841fd5e652e63be5f87afbcbd
```

The eleven orbits consist of nine unit-lift types, one binary-cycle type, and
one binary-square type. Their labelled orbit sizes sum to 245.

## Interpretation

The exhaustive run is finite supporting evidence and a regression artifact.
It does not prove the arbitrary-variable statement; the separate mathematical
argument carries that claim. Conversely, the proof draft does not make the
independent implementation trusted without code and mathematical review.

The result applies only under a constant four-clause promise. It does not
provide a polynomial-time algorithm for unrestricted 3-SAT, change its
NP-completeness, or imply anything about P versus NP.

## Discrepancy handling

Never average away or overwrite a mismatch. Preserve:

- declared variable count and complete formula;
- truth-table status and first model;
- structural witness and witness-validity result;
- minimal-core and orbit-certificate data when applicable;
- exact command and environment; and
- input, outcome, representative-list, and file hashes.

A confirmed counterexample belongs under `negative-results/` and must be linked
to issue #5.
