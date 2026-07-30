# Experiments

Each experiment record must include:

- the exact command used to run it;
- the Git commit identifier;
- Python and dependency versions;
- a machine description;
- input provenance and checksums;
- the deterministic seed (when one is used);
- raw outputs and summarized outputs; and
- an explicit statement that this baseline operates only over a finite domain.

The baseline solver exhaustively enumerates assignments and is therefore not
intended to establish behavior beyond the finite instances recorded with an
experiment.

## Current Experiments

- [DPLL Agreement v1](dpll-agreement-v1/README.md) records case-by-case
  finite-domain agreement between the deterministic DPLL and brute-force
  reference solvers.
- [Erdős #475 at `p = 29`](erdos-475-p29/README.md) records an exhaustive
  fixed-prime strong-sequencing verification over 9,587,579 scaling orbits.
- [Erdős #475 at `p = 31`](erdos-475-p31/README.md) records an exhaustive
  fixed-prime strong-sequencing verification over 35,792,567 scaling orbits.
