#!/usr/bin/env python3
"""Enumerate p=31 scaling orbits and generate strong-sequencing witnesses."""

from __future__ import annotations

import argparse
import gc
import hashlib
import itertools
import math
import os
import struct
import time
from pathlib import Path

import numpy as np
from numba import get_num_threads, njit, prange, set_num_threads


P = 31
NONZERO_MASK = sum(1 << x for x in range(1, P))
MAGIC = b"E475P31\x01"
BLOCK_HEADER = struct.Struct("<BBI")
FULL_MAX_R = 15
FULL_ORBIT_COUNT = 35_792_567
FULL_SHA256 = "01868e2ef50e71952ab0de3089256445dd5019bd0e4a55df78b16da2707b1e73"
PRNG_MULTIPLIER = np.uint64(0x9E3779B97F4A7C15)


@njit
def _xorshift64(state: np.uint64) -> np.uint64:
    state ^= state << np.uint64(13)
    state ^= state >> np.uint64(7)
    state ^= state << np.uint64(17)
    return state


@njit
def _popcount(value: np.uint64) -> int:
    count = 0
    while value:
        value &= value - np.uint64(1)
        count += 1
    return count


@njit
def _collision_score(
    order: np.ndarray, size: int, p: int, total: int
) -> int:
    """Count repeated partial sums under the strong endpoint convention."""
    seen = np.zeros(p, np.uint8)
    seen[0] = 1
    partial = 0
    collisions = 0
    for index in range(size):
        partial = (partial + int(order[index])) % p
        allowed_return = index == size - 1 and total == 0 and partial == 0
        if seen[partial] and not allowed_return:
            collisions += 1
        seen[partial] = 1
    return collisions


@njit
def _solve_one(
    p: int, a_mask: np.uint64, seed: np.uint64, output: np.ndarray
) -> int:
    size = _popcount(a_mask)
    base = np.empty(p - 1, np.int16)
    position = 0
    total = 0
    for value in range(1, p):
        if (a_mask >> np.uint64(value)) & np.uint64(1):
            base[position] = value
            position += 1
            total = (total + value) % p

    state = seed | np.uint64(1)
    best_global = 999
    for restart in range(500):
        order = base.copy()
        for index in range(size - 1, 0, -1):
            state = _xorshift64(state)
            swap_index = int(state % np.uint64(index + 1))
            value = order[index]
            order[index] = order[swap_index]
            order[swap_index] = value

        current = _collision_score(order, size, p, total)
        best_global = min(best_global, current)
        if current == 0:
            for index in range(size):
                output[index] = order[index]
            return restart

        plateau_steps = 0
        for _ in range(120):
            best = current
            best_i = -1
            best_j = -1
            ties = 0
            state = _xorshift64(state)
            offset = int(state % np.uint64(size))
            for delta in range(size):
                i = (offset + delta) % size
                for j in range(i + 1, size):
                    value = order[i]
                    order[i] = order[j]
                    order[j] = value
                    candidate = _collision_score(order, size, p, total)
                    order[j] = order[i]
                    order[i] = value
                    if candidate < best:
                        best = candidate
                        best_i = i
                        best_j = j
                        ties = 1
                    elif candidate == best:
                        ties += 1
                        state = _xorshift64(state)
                        if int(state % np.uint64(ties)) == 0:
                            best_i = i
                            best_j = j
            if best_i < 0:
                break
            if best < current:
                value = order[best_i]
                order[best_i] = order[best_j]
                order[best_j] = value
                current = best
                plateau_steps = 0
            elif plateau_steps < 8:
                value = order[best_i]
                order[best_i] = order[best_j]
                order[best_j] = value
                plateau_steps += 1
            else:
                break
            best_global = min(best_global, current)
            if current == 0:
                for index in range(size):
                    output[index] = order[index]
                return restart
    return -best_global - 1


@njit
def _canonical_mask(
    mask: np.uint64, p: int, inverses: np.ndarray
) -> bool:
    size = _popcount(mask)
    original = np.empty(size, np.int16)
    position = 0
    for value in range(1, p):
        if (mask >> np.uint64(value)) & np.uint64(1):
            original[position] = value
            position += 1
    scaled = np.empty(size, np.int16)
    for pivot_index in range(size):
        inverse = int(inverses[int(original[pivot_index])])
        for index in range(size):
            scaled[index] = (int(original[index]) * inverse) % p
        for index in range(1, size):
            value = scaled[index]
            scan = index - 1
            while scan >= 0 and scaled[scan] > value:
                scaled[scan + 1] = scaled[scan]
                scan -= 1
            scaled[scan + 1] = value
        for index in range(size):
            if scaled[index] < original[index]:
                return False
            if scaled[index] > original[index]:
                break
    return True


@njit(parallel=True)
def _canonical_flags(
    masks: np.ndarray, p: int, inverses: np.ndarray
) -> np.ndarray:
    result = np.empty(masks.size, np.uint8)
    for index in prange(masks.size):
        result[index] = 1 if _canonical_mask(masks[index], p, inverses) else 0
    return result


@njit(parallel=True)
def _solve_all(
    p: int, a_masks: np.ndarray, seeds: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    orders = np.zeros((a_masks.size, p - 1), np.int16)
    restarts = np.empty(a_masks.size, np.int16)
    for index in prange(a_masks.size):
        restarts[index] = _solve_one(
            p, a_masks[index], seeds[index], orders[index]
        )
    return orders, restarts


def euler_phi(n: int) -> int:
    result = n
    remaining = n
    divisor = 2
    while divisor * divisor <= remaining:
        if remaining % divisor == 0:
            while remaining % divisor == 0:
                remaining //= divisor
            result -= result // divisor
        divisor += 1
    if remaining > 1:
        result -= result // remaining
    return result


def burnside_orbit_count(p: int, r: int) -> int:
    group_order = p - 1
    if not 0 <= r <= group_order:
        return 0
    numerator = 0
    for order in range(1, group_order + 1):
        if group_order % order == 0 and r % order == 0:
            numerator += euler_phi(order) * math.comb(
                group_order // order, r // order
            )
    return numerator // group_order


def canonical_masks_for_layer(
    r: int, inverses: np.ndarray
) -> tuple[np.ndarray, int]:
    if r == 0:
        return np.array([0], dtype=np.uint64), 1
    candidate_count = math.comb(P - 2, r - 1)
    masks = np.fromiter(
        (
            (1 << 1) | sum(1 << value for value in tail)
            for tail in itertools.combinations(range(2, P), r - 1)
        ),
        dtype=np.uint64,
        count=candidate_count,
    )
    flags = _canonical_flags(masks, P, inverses)
    canonical = masks[flags.astype(bool)]
    del masks, flags
    return canonical, candidate_count


def modes_for_layer(r: int) -> list[int]:
    modes: list[int] = []
    if r >= 1:
        modes.append(0)
    if r <= FULL_MAX_R - 1:
        modes.append(1)
    return modes


def serialize_records(
    b_masks: np.ndarray, orders: np.ndarray, order_size: int
) -> bytes:
    records = np.empty((b_masks.size, 4 + order_size), dtype=np.uint8)
    records[:, 0] = (b_masks & np.uint64(0xFF)).astype(np.uint8)
    records[:, 1] = ((b_masks >> np.uint64(8)) & np.uint64(0xFF)).astype(
        np.uint8
    )
    records[:, 2] = ((b_masks >> np.uint64(16)) & np.uint64(0xFF)).astype(
        np.uint8
    )
    records[:, 3] = ((b_masks >> np.uint64(24)) & np.uint64(0xFF)).astype(
        np.uint8
    )
    records[:, 4:] = orders[:, :order_size].astype(np.uint8)
    return records.tobytes(order="C")


def generate(output: Path, max_r: int, threads: int) -> tuple[int, str, float]:
    available_threads = get_num_threads()
    set_num_threads(min(threads, available_threads))
    actual_threads = get_num_threads()
    inverses = np.array(
        [0] + [pow(value, -1, P) for value in range(1, P)], dtype=np.int16
    )

    # Compile kernels before timing and before opening the output file.
    _canonical_flags(np.array([2], np.uint64), P, inverses)
    _solve_all(P, np.array([2], np.uint64), np.array([1], np.uint64))

    started = time.perf_counter()
    digest = hashlib.sha256()
    total_orbits = 0
    worst_restart = 0
    with output.open("wb") as handle:
        handle.write(MAGIC)
        handle.write(bytes((max_r,)))
        for r in range(max_r + 1):
            b_masks, candidate_count = canonical_masks_for_layer(r, inverses)
            expected = burnside_orbit_count(P, r)
            if b_masks.size != expected:
                raise RuntimeError(
                    f"layer r={r}: enumerated {b_masks.size} orbits, expected {expected}"
                )
            modes = modes_for_layer(r)
            for mode in modes:
                a_masks = (
                    b_masks.copy()
                    if mode == 0
                    else np.bitwise_xor(b_masks, np.uint64(NONZERO_MASK))
                )
                seeds = (
                    a_masks * PRNG_MULTIPLIER + np.uint64(P + mode * 131)
                )
                orders, restarts = _solve_all(P, a_masks, seeds)
                if np.any(restarts < 0):
                    failing = int(np.flatnonzero(restarts < 0)[0])
                    raise RuntimeError(
                        f"search failed at r={r}, mode={mode}, "
                        f"B={int(b_masks[failing])}, "
                        f"score={-int(restarts[failing]) - 1}"
                    )
                order_size = r if mode == 0 else P - 1 - r
                raw = serialize_records(b_masks, orders, order_size)
                handle.write(BLOCK_HEADER.pack(r, mode, int(b_masks.size)))
                handle.write(raw)
                digest.update(bytes((r, mode)))
                digest.update(raw)
                total_orbits += int(b_masks.size)
                worst_restart = max(worst_restart, int(restarts.max()))
                del a_masks, seeds, orders, restarts, raw
                gc.collect()
            elapsed = time.perf_counter() - started
            print(
                f"layer r={r} orbit_reps={b_masks.size} "
                f"candidates={candidate_count} modes={modes} "
                f"total_orbits={total_orbits} elapsed_seconds={elapsed:.2f}",
                flush=True,
            )
            del b_masks
            gc.collect()

    elapsed = time.perf_counter() - started
    hexdigest = digest.hexdigest()
    print(
        f"GENERATED max_r={max_r} orbits={total_orbits} sha256={hexdigest} "
        f"worst_restart={worst_restart} threads={actual_threads} "
        f"elapsed_seconds={elapsed:.2f} output={output}",
        flush=True,
    )
    if max_r == FULL_MAX_R:
        if total_orbits != FULL_ORBIT_COUNT:
            raise RuntimeError(
                f"full run has {total_orbits} orbits; expected {FULL_ORBIT_COUNT}"
            )
        if hexdigest != FULL_SHA256:
            raise RuntimeError(
                f"full-run digest {hexdigest} does not match {FULL_SHA256}"
            )
    return total_orbits, hexdigest, elapsed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--max-r", type=int, default=FULL_MAX_R, choices=range(FULL_MAX_R + 1)
    )
    parser.add_argument(
        "--threads", type=int, default=min(16, os.cpu_count() or 1)
    )
    parser.add_argument(
        "--force", action="store_true", help="overwrite an existing output file"
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.threads < 1:
        raise SystemExit("--threads must be positive")
    if args.output.exists() and not args.force:
        raise SystemExit(f"refusing to overwrite {args.output}; pass --force")
    generate(args.output, args.max_r, args.threads)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

