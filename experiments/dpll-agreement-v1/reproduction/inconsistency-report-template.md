# DPLL Agreement v1 discrepancy report

Every discrepancy must be retained individually. Do not average, summarize
away, omit, or overwrite a mismatch with a later successful run.

## Metadata

- Reporter / GitHub username:
- Discovery time (UTC):
- Repository: `ApacheWang/open-np-hard-research`
- Issue: `#1`
- Implementation commit: `aeaac15a822ce96a42b3c401100d1caf0cb3f885`
- Evidence commit: `fccd852ec984fc853fa87e92c49aba85e6947a8b`
- Check type: Git integrity / replay / truth-table oracle / model validation /
  DPLL shard / byte identity

## Environment

Attach `audit/environment-record.json`, and record:

- OS and architecture:
- Full `sys.version`:
- Python executable SHA-256:
- Git, pip, setuptools, and pytest versions:
- `PYTHONHASHSEED`, `PYTHONUTF8`, `LC_ALL`, `LANG`, and `TZ`:
- Exact `command_argv`:
- Working-tree status:

## Hashes

| Object | Expected | Actual |
|---|---|---|
| Implementation commit | `aeaac15a822ce96a42b3c401100d1caf0cb3f885` | |
| Evidence commit | `fccd852ec984fc853fa87e92c49aba85e6947a8b` | |
| Evidence Git blob | `975eb0e54b8d06de1d7b4521c9d1e927f5aeee6f` | |
| Evidence file SHA-256 | `6303992c6576db55bc4d69f38d5de187b0b32948c9ded1a9f947f06c8737c8c2` | |
| Input SHA-256 | `1b8aca8519ae85b3c35be83ea78b86c4715a2f1aaf28cf1d0e336da6de9df147` | |
| Outcome SHA-256 | `9b8b9d5580b8d1a2a79f2c50198aabab4cb14bf0ba53a3538a7c7a90eb4d8284` | |

## Classification

- [ ] Commit or Git blob mismatch
- [ ] Published raw bytes mismatch
- [ ] Environment/command metadata only; all cases match
- [ ] Case order, number, ID, or formula mismatch
- [ ] Input or outcome digest mismatch
- [ ] SAT/UNSAT status mismatch
- [ ] Invalid reported SAT model
- [ ] Brute-force first-model mismatch
- [ ] DPLL unit-propagation or branch-order mismatch
- [ ] `mismatch` flag/list mismatch
- [ ] Other:

## Complete case record

Repeat this section for every affected case.

### Case `<case_number>` / `<case_id>`

- Shard: `int(case_id, 16) % 16 = <n>`
- `variable_count`:
- Complete formula:

```json
[]
```

- Published brute-force outcome:

```json
{}
```

- Published DPLL outcome:

```json
{}
```

- Replayed brute-force outcome:

```json
{}
```

- Replayed DPLL outcome:

```json
{}
```

- Independent truth-table outcome:

```json
{"status": "", "model": null}
```

- Independent recursive-DPLL outcome:

```json
{"status": "", "model": null}
```

- Exact reproduction argv:
- Reproduction frequency:
- Initial root-cause analysis:

## Attachments

Include SHA-256 for every attached file:

- `environment-record.json`
- `published-results.json`
- `replayed-results.json`
- `independent-summary.json`
- `independent-mismatches.json`
- project-test, replay, and verifier stdout/stderr logs

## Scope conclusion

State whether the discrepancy affects the 3,050-case finite family or only
platform metadata. Do not generalize the report into an unrestricted
correctness, complexity, or P-versus-NP claim.
