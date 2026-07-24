# Independent reproduction kit for DPLL Agreement v1

This directory implements the independent review requested by issue #1. It is
bound to:

- implementation commit `aeaac15a822ce96a42b3c401100d1caf0cb3f885`;
- evidence commit `fccd852ec984fc853fa87e92c49aba85e6947a8b`;
- evidence file `experiments/dpll-agreement-v1/results.json`.

The recorded finite domain contains exactly 3,050 canonical formulas. Agreement
on that finite set is not a proof of unrestricted solver correctness, a
complexity bound, or a conclusion about P versus NP.

## Run

From this directory on Linux or macOS:

```sh
./run-posix.sh
```

Or directly:

```sh
python3 reproduce.py \
  --workdir ./dpll-agreement-audit \
  --python "$(command -v python3)" \
  --full-dpll
```

On the exact recorded Windows/Python environment, run:

```powershell
.\run-windows-exact.ps1
```

The orchestrator clones a dedicated checkout, verifies the two commits and
critical Git blobs, extracts the published evidence as raw Git bytes, installs
the bound implementation in a clean virtual environment, runs its tests,
executes the published `command_argv` with `shell=False`, and invokes the
independent verifier.

## Independent verifier

`independent_verify.py` imports only the Python standard library. It:

1. reconstructs the canonical input sequence independently;
2. recomputes every case ID plus the input and outcome SHA-256 streams;
3. solves all 3,050 formulas with an integer-independent truth-table oracle;
4. validates every reported SAT model against the complete formula;
5. compares the repository brute-force model with the oracle's first model;
6. reimplements deterministic DPLL recursively with `frozenset` clauses;
7. checks DPLL on a deterministic shard, or all cases with `--full-dpll`;
8. preserves complete formulas and both raw solver outcomes for every error.

The default shard is selected without discretion:

```text
shard_count = 16
shard_index = int(SHA256(evidence_commit), 16) mod 16 = 3
case_shard  = int(case_id, 16) mod 16
```

Expected shard 3 contains 191 cases (185 SAT and 6 UNSAT) and has input digest
`a037ae7eb4a29b7d09bdb4a09bde2c11556f9d36e2848391f1f5e5c950c765e5`.

## Bound values

| Item | Expected value |
|---|---|
| Formula count | `3050` |
| SAT / UNSAT | `2928 / 122` |
| Mismatches | `0` |
| Input SHA-256 | `1b8aca8519ae85b3c35be83ea78b86c4715a2f1aaf28cf1d0e336da6de9df147` |
| Outcome SHA-256 | `9b8b9d5580b8d1a2a79f2c50198aabab4cb14bf0ba53a3538a7c7a90eb4d8284` |
| Evidence file SHA-256 | `6303992c6576db55bc4d69f38d5de187b0b32948c9ded1a9f947f06c8737c8c2` |
| Evidence Git blob | `975eb0e54b8d06de1d7b4521c9d1e927f5aeee6f` |

`expected-values.json` contains the machine-readable values.

## Output

The audit directory retains:

- `environment-record.json`: OS, architecture, Python build and executable
  hash, locale, selected environment variables, Git state, package versions,
  commands, hashes, and exit codes;
- `published-results.json`: the exact evidence Git blob;
- `replayed-results.json`: the local replay;
- `independent-summary.json`: independent verification summary;
- `independent-mismatches.json`: every discrepancy with the complete formula
  and raw outcomes;
- stdout/stderr logs for installation, project tests, replay, and verification.

A final-file SHA mismatch on a different OS or Python build can be an expected
environment/command metadata difference. The semantic comparison excludes only
those platform-dependent fields and still requires the full cases and both
internal digests to match exactly.

When a discrepancy is confirmed, use `inconsistency-report-template.md` and do
not average, omit, or overwrite a failing case.
