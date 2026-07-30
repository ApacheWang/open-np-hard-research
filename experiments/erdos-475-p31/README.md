# Erdős #475 at the fixed prime `p = 31`

Status: `experimentally-tested` finite-domain result; independent review pending.

Public review and prior-art discussion are tracked in [Issue
#12](https://github.com/ApacheWang/open-np-hard-research/issues/12). The
companion fixed-prime check for `p = 29` is [recorded separately](../erdos-475-p29/README.md).

This directory records an exhaustive computational verification for one fixed
prime. It establishes the statement below for `p = 31` only. It does **not**
resolve Erdős Problem #475 for every prime, provide a uniform proof, or
establish anything about P versus NP. It also makes no novelty or priority
claim for this fixed-prime computation.

## Exact finite claim

Write `F_31` for the integers modulo 31 and let `U = F_31 \ {0}`. For every
nonempty subset `A` of `U`, there is an ordering `a_1, ..., a_k` of its elements
such that, with

```text
s_0 = 0,
s_i = a_1 + ... + a_i  (mod 31),
```

the values `s_0, ..., s_k` are pairwise distinct, with the sole permitted
exception `s_k = s_0 = 0` when the sum of all elements of `A` is zero.

This is the stronger sequenceability convention used in part of the
literature. In particular, it implies that the nonempty partial sums are
pairwise distinct, as requested on the [Erdős Problems #475
page](https://www.erdosproblems.com/475).

## Why the enumeration covers every nonempty `A`

Multiplication by any `lambda` in `F_31^*` preserves the claim. If
`(a_1, ..., a_k)` works for `A`, then `(lambda a_1, ..., lambda a_k)` works for
`lambda A`, because every partial sum is multiplied by the same nonzero
`lambda`. It is therefore enough to check one representative from each
multiplicative orbit of subsets.

For an `r`-subset `B` of `U`, the generator uses the lexicographically least
sorted set among all `lambda B` as its canonical representative. Every nonempty
canonical representative contains 1: scaling any selected element to 1 gives
an orbit member whose first sorted entry is 1, which precedes every orbit member
without 1.

The enumeration uses `B` only as an orbit index:

- for `1 <= r <= 14`, it checks both `A = B` and `A = U \ B`;
- for `r = 0`, it checks `A = U`;
- for `r = 15`, it checks `A = B`.

Thus sizes `1,...,15` and `16,...,30` are all covered. Complementation is
equivariant under scaling, `lambda(U \ A) = U \ lambda A`, so canonical
`B`-orbits also index all complementary `A`-orbits. The computation does not
infer sequenceability of a set from sequenceability of its complement; it
generates and checks a separate ordering for `U \ B`.

## Burnside count

The group `F_31^*` is cyclic of order 30. A multiplier of order `d` has `30/d`
cycles of length `d` on `U`. It fixes an `r`-subset exactly when that subset is
a union of these cycles. Burnside's lemma therefore gives

```text
N_r = (1/30) * sum_{d | gcd(30,r)} phi(d) * C(30/d, r/d).
```

For `r = 0,...,15`, the counts are:

```text
1, 1, 15, 136, 917, 4751, 19811, 67860,
195143, 476913, 1001603, 1820910, 2883289,
3991995, 4847637, 5170604
```

Pairing sizes `r` and `30-r` as above yields

```text
2 * sum_{r=0}^{14} N_r + N_15 - 1 = 35,792,567
```

nonempty subset orbits. Equivalently, the total follows directly from

```text
(1/30) * sum_{d | 30} phi(d) * 2^(30/d) - 1 = 35,792,567.
```

The implementation enumerates 268,435,456 candidate masks containing 1 over
the layers `r = 1,...,15`, plus the empty index at `r = 0`: 268,435,457
candidate inputs in total before canonical filtering. The largest layer starts
with `C(29,14) = 77,558,760` candidates.

## Trust boundary

[`generate.py`](generate.py) performs two jobs: it enumerates canonical orbit
representatives and uses deterministic local search to propose one ordering for
each represented set `A`. The search heuristic is not trusted as a proof step;
failure to find an ordering would be inconclusive.

[`verify.py`](verify.py) is a separate executable and imports no generator code.
For every witness block it independently checks:

1. the Burnside-predicted record count;
2. the size and canonicality of every `B` mask;
3. absence of duplicate canonical masks;
4. exact membership and uniqueness of every element in the proposed ordering;
5. the strong partial-sum condition, including the zero-sum endpoint rule; and
6. the canonical result-stream SHA-256.

Canonicality, uniqueness, and the exact Burnside count together imply that no
orbit in a block is missing. Scaling then transfers each checked representative
ordering to every set in that orbit.

The verifier uses its own inverse search and validation kernels. Both programs
use Python integers for the Burnside calculation and exact integer arithmetic
modulo 31 for witness checking; no floating-point mathematical decision is
made.

Here, "independent verifier" means a separate process and code path that does
not import or call the generator. It does not mean independent authorship or an
independent toolchain: both scripts are distributed together and use the same
Python/Numba runtime. Reproduction with a separately developed verifier remains
desirable.

## Reproduction

Python 3.11 or newer is required. The recorded run used Python 3.13.14,
NumPy 2.3.5, and Numba 0.64.0. From this directory:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Run the unit and smoke tests:

```powershell
.venv\Scripts\python -m pytest tests -q
```

The smoke domain uses `r <= 2` and contains 33 orbits. It checks the file
boundary between the generator and independent verifier but is not the full
finite result:

```powershell
$smoke = Join-Path $env:TEMP "erdos-475-p31-smoke.e475"
.venv\Scripts\python generate.py --max-r 2 --threads 2 --output $smoke --force
.venv\Scripts\python verify.py $smoke
```

Run the complete enumeration and then verify it in a separate process:

```powershell
$witness = Join-Path $env:TEMP "erdos-475-p31-full.e475"
.venv\Scripts\python generate.py --max-r 15 --threads 16 --output $witness --force
.venv\Scripts\python verify.py $witness
```

The expected final verifier line is:

```text
VERIFIED max_r=15 orbits=35792567 sha256=01868e2ef50e71952ab0de3089256445dd5019bd0e4a55df78b16da2707b1e73
```

For a full run, both executables hard-code and require that exact stream
digest. The digest is over the canonical mathematical record stream, not over
the container file. Blocks are ordered by increasing `r`, with mode 0 (`A=B`)
before mode 1 (`A=U\B`) when both occur. The digest receives the two bytes
`(r, mode)` once per block and then, for every record in deterministic
enumeration order, the four-byte little-endian `B` mask followed by the ordered
residues as one byte each.

The binary witness starts with the eight-byte magic `E475P31\x01` and a
one-byte `max_r`. Each block has a little-endian `<r:uint8, mode:uint8,
count:uint32>` header followed by fixed-size records. Generated `*.e475` files
are intentionally ignored and are not part of the repository.

## Recorded full run

The artifact was prepared on repository base commit
`f44a24e125e1b51662ee9701d89859fa8e9c0770`; the experiment files were
uncommitted during the run. File checksums and the exact observed commands and
outputs are recorded in [`RUN-2026-07-29.md`](RUN-2026-07-29.md). After these
files are committed, reproductions should record the commit containing them
with `git rev-parse HEAD`.

The recorded machine had an Intel Core i7-11800H CPU (8 cores, 16 logical
processors), 31.67 GiB RAM, and Windows 10 version 10.0.19045. The initial
generator's internal timed region took 860.70 seconds. After the stream digest
was frozen into the repository version, that exact generator was run over the
full domain again in 696.60 seconds and produced a byte-identical witness. Full
verifier runs took between about 38 and 51 seconds. The temporary witness is
680,058,977 bytes (648.555 MiB). The generator was observed at about 0.731 GiB
peak resident memory and the verifier at about 0.649 GiB; allow extra headroom
for the Python runtime and operating system.

There is no external input dataset. Inputs are generated exactly from subsets
of `F_31^*`. For an `A` mask and mode, the deterministic search seed is

```text
(A_mask * 0x9e3779b97f4a7c15 + 31 + 131*mode) mod 2^64,
```

and the search uses the xorshift64 transition implemented in `generate.py`.

## Scope, review, and attribution

This experiment is a fixed-parameter exhaustive result, not a solution of the
unrestricted problem. It makes no priority or novelty claim. Related-work
review, an independently developed verifier, and external reproduction remain
desirable before any broader mathematical claim.

This directory does not assign solver or theorem-author credit. Software,
experiment execution, mathematical reductions, verification, review, and other
work must be recorded under their actual roles. Any result-specific
mathematical credit requires the documented substantive contribution,
responsibility, approval, and review records specified in
[`GOVERNANCE.md`](../../GOVERNANCE.md). Repository ownership, project
initiation, maintenance, or general participation does not confer such credit.
