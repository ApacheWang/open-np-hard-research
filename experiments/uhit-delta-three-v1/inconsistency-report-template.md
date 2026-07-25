# UHIT deficiency-three kernel discrepancy

## Metadata

- Reporter:
- Discovery time (UTC):
- Repository commit:
- Check type: project certificate / labelled exact-cover enumeration / complete
  kernel census / width profile / reduction-order confluence / signed orbit /
  generated corpus / deletion witness / hash / tamper detection
- Exact command:
- OS, architecture, full Python version, and C++ compiler version:

## Formula or profile

- Variable count:
- Clause count:
- Deficiency:
- Width profile:
- Complete canonical formula:

```json
[]
```

## Raw outcomes

### Exact hitting and weight checks

```json
{}
```

### C++ kernel-census output

```json
{}
```

### Independent Python census verification

```json
{}
```

### First-candidate reduction

```json
{}
```

### Last-candidate reduction

```json
{}
```

### Project certificate

```json
{}
```

## Reduction traces

Include every selected literal, main clause, side clause, resolvent, before and
after hash, count, exact weight, and hitting result for both orders.

## Hashes

| Item | Expected | Actual |
|---|---|---|
| `n=3` input | `a119b317cfa6d5c98bfdfb6b0d61c4d101aa394ea7c987a9366000f3f66e3a89` | |
| `n=3` outcome | `e8c332a7f7156395c1a6c3e3b62aaea14bd1a7089f540b955eb69a5531268d44` | |
| `n=4` input | `1f386891f9b3281999f4d791ee7d5b11ea6ae09beb894d08761aae2c8e4f1d4e` | |
| `n=4` outcome | `a99d94ef3943072fabd3f2a2345baa43362dd01816dcda42ae171d45beb89542` | |
| Kernel-census source | `bd39af4abd753fc06dc114125323b1a998427c2ffa3e75f91793da5cb030426b` | |
| Recorded kernel census | `bdb6cf51a231bc97353678bde2679fe20f32dd40f4264e7111086a2a8312b3f8` | |
| Width profiles | `68ece108a9d0772037ef744d5493e6a043986d18118be433fe904817cc487d92` | |
| Kernel representatives | `0450a0cc7f931111ad078919a887f882e4de6bfbb67f031ba36ae31a8b336dbb` | |
| Kernel-census semantic | `b8e3e31ac3f55533e17c01b49cd1e39785165a97ed64a0fcd5b18f6aabc4574b` | |
| Generated corpus | `1a7e52b51492a0271a28653b12d090f2e2667623b62897befd2b7d4517b8e9af` | |
| Overall semantic | `40136c60b1a5f4405dfb449e6df6bd8445bc2391b5e6c2c276a011dea0e6c284` | |

## Classification

- [ ] False acceptance
- [ ] False rejection
- [ ] Invalid labelled exact-cover enumeration
- [ ] Missing or extra admissible width profile
- [ ] Invalid C++ kernel-census enumeration
- [ ] Invalid singular-DP step
- [ ] Reduction-order disagreement
- [ ] Terminal kernel exceeds the literature bound
- [ ] Signed-isomorphism orbit discrepancy
- [ ] Incorrect automorphism order or labelled orbit size
- [ ] Incorrect labelled count for a width profile
- [ ] `n=7` class is not `K2`
- [ ] Invalid clause-deletion witness
- [ ] Nondeterministic semantic hash
- [ ] Recorded census differs from replay
- [ ] Tamper-detection failure
- [ ] Environment-only final-file difference
- [ ] Other

## Scope

State whether the discrepancy concerns direct certificate soundness,
implementation completeness for the literature-backed promised class, the
finite kernel census, or only a recorded artifact. Do not generalize it into an
unrestricted SAT or P-versus-NP claim.
