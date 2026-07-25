# UHIT deficiency-three kernel verification v1

This experiment supports issue #9 and the literature-backed structural
integration in
[`foundations/uhit-deficiency-three.md`](../../foundations/uhit-deficiency-three.md).
It uses only the Python standard library and imports no project code.

## Independent design

The verifier is split into three reviewable modules:

- `verify_common.py`: formula representation, exact dyadic weight, hitting
  checks, deletion witnesses, singular DP, independent certificates, and the
  tight `K2` construction;
- `verify_enumeration.py`: exact-cover generation and signed-variable
  isomorphism quotienting; and
- `verify.py`: deterministic orchestration, generated positive cases, negative
  and tampered cases, hashes, environment capture, and mismatch retention.

Every mismatch preserves the complete formula, both reduction outcomes, the
terminal kernels, and all trace data.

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

## Replay

From the repository root:

```sh
python experiments/uhit-delta-three-v1/verify.py \
  --max-variable 4 \
  --generated-count 1000 \
  --seed 20260725 \
  --max-extensions 24 \
  --output experiments/uhit-delta-three-v1/replayed-results.json
```

A mismatch or failed negative check causes a nonzero exit.

## Recorded semantic values

```text
mismatch_count       = 0
semantic_sha256      = 6ff973d7a5df7884756ef3e8c398bf2a031e1f7801f9a7b526f235b2e235f5b3
results.json SHA256  = bf86e26a704e3bb5b35d948f01b846e1db8700ac79186af60d0f70b5542d1769
```

The final file hash includes the timestamp, executable path, command arguments,
and environment. Cross-platform replays should compare the semantic and
component hashes rather than expecting byte-identical result files.

The semantic hash was reproduced with multiple `PYTHONHASHSEED` values.

## Interpretation

The finite enumeration and generated corpus are falsification attempts and
regression artifacts. The arbitrary-size seven-variable kernel bound is the
published theorem `NV(3)=7`; it is not inferred from these computations.

This track is restricted to unsatisfiable hitting clause-sets of deficiency
three. It is not an algorithm for unrestricted 3-SAT, not a classification of
all minimally unsatisfiable deficiency-three formulas, and not evidence for a
P-versus-NP conclusion.
