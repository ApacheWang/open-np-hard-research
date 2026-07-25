# Low-deficiency minimal-unsatisfiability verification v1

This experiment supports issue #7 and the literature-derived normal-form integration in
[`foundations/minimal-unsat-low-deficiency.md`](../../foundations/minimal-unsat-low-deficiency.md).
It does not import project code.

## Independent design

`verify.py`, `verify_common.py`, `verify_generation.py`, and
`verify_normal_forms.py` use only the Python standard library and a representation based on
`frozenset`. It independently implements:

- canonical clauses of width one through three;
- a bit-mask truth-table SAT oracle;
- direct minimality checks by deleting every clause;
- strict singular Davis--Putnam reduction;
- the deficiency-one empty-clause normal form;
- the deficiency-two contradictory-cycle normal form; and
- deterministic inverse singular-DP generation for larger positive cases.

Every mismatch retains the complete formula, truth-table result, deletion
failure or models, classifier result, reduction count, and deficiency.

## Exhaustive domain

The exhaustive portion covers every distinct, non-tautological clause-set over
variable labels `{1,2,3}` that:

- uses nonempty clauses of width at most three;
- contains at most five clauses; and
- has **actual** deficiency one or two, computed from variables that occur.

This is exactly the complete canonical width-at-most-three domain for at most
three occurring variables at these two deficiencies.

The run checks 80,733 formulas:

| Deficiency | Formulas | Minimally UNSAT | Classifier accepts | Mismatches |
|---:|---:|---:|---:|---:|
| 1 | 14,911 | 269 | 269 | 0 |
| 2 | 65,822 | 269 | 269 | 0 |
| **Total** | **80,733** | **538** | **538** | **0** |

## Generated arbitrary-size corpus

A second deterministic corpus starts from `{bottom}` or a contradictory cycle
and independently reverses between one and eighteen strict singular-DP steps.
It contains 2,000 accepted formulas, reaching 24 variables and 26 clauses.
This corpus tests scaling and non-1-singular extensions; it is positive evidence,
not an exhaustive domain.

## Replay

From the repository root:

```sh
python experiments/mu-low-deficiency-v1/verify.py \
  --max-variable 3 \
  --generated-count 2000 \
  --seed 20260725 \
  --output experiments/mu-low-deficiency-v1/replayed-results.json
```

A mismatch is written in full and causes a nonzero exit.

## Recorded semantic values

```text
formula_count       = 80733
minimally_unsat     = 538
mismatch_count      = 0
input_sha256        = d0b96486b8267cd369a1fd481897fc0db7b219304b65aff9616c904739f57e2b
outcome_sha256      = dec1812dc8fa0a197286974be739f17d6455bd212a6529d055b21ea21d8942f3
generated_sha256    = 9e75d885d24366803684440c4643cb1e88b0a3531ee2bf47f9e7d8c406f39b83
results.json SHA256 = 112e06a51a4b049b6e46cafa3c5d0f44bd8838db813be2642de86978337f9bfa
```

The final file hash includes environment, executable path, command arguments,
and generation time. Replays on other systems should compare the input,
outcome, and generated-corpus hashes rather than expecting byte identity.

## Interpretation

The finite run is a falsification attempt and regression artifact. Completeness
for arbitrary-size minimally unsatisfiable formulas of deficiency one and two is
an attributed literature theorem, not a conclusion inferred from these 80,733
cases.

This track does not decide unrestricted SAT, classify deficiency three, or imply
anything about P versus NP.
