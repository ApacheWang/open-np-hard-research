#!/usr/bin/env python3
"""Independent exact verifier for the Erdős #475, p=31 witness stream."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import math
import struct
from pathlib import Path
from typing import BinaryIO, Iterable, Sequence

import numpy as np
from numba import njit, prange


P = 31
NONZERO_MASK = sum(1 << x for x in range(1, P))
MAGIC = b"E475P31\x01"
BLOCK_HEADER = struct.Struct("<BBI")
FULL_MAX_R = 15
FULL_ORBIT_COUNT = 35_792_567
FULL_SHA256 = "01868e2ef50e71952ab0de3089256445dd5019bd0e4a55df78b16da2707b1e73"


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
    """Number of r-subset orbits under multiplication by F_p^*."""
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


def _mask_elements(mask: int, p: int) -> tuple[int, ...]:
    return tuple(x for x in range(1, p) if mask & (1 << x))


def is_canonical_mask(mask: int, p: int) -> bool:
    """Whether mask is the lexicographically least set in its scaling orbit."""
    valid_mask = (1 << p) - 2
    if mask < 0 or mask & ~valid_mask:
        return False
    elements = _mask_elements(mask, p)
    if not elements:
        return True
    if elements[0] != 1:
        return False
    for pivot in elements:
        inverse = pow(pivot, -1, p)
        scaled = tuple(sorted((x * inverse) % p for x in elements))
        if scaled < elements:
            return False
    return True


def canonical_masks(p: int, r: int) -> Iterable[int]:
    """Reference iterator used by tests and small audits, not full verification."""
    if r == 0:
        yield 0
        return
    for tail in itertools.combinations(range(2, p), r - 1):
        mask = (1 << 1) | sum(1 << x for x in tail)
        if is_canonical_mask(mask, p):
            yield mask


def is_strong_sequencing(p: int, a_mask: int, order: Sequence[int]) -> bool:
    """Check s_0,...,s_k, allowing s_k=s_0 only when sum(A)=0."""
    valid_mask = (1 << p) - 2
    if a_mask < 0 or a_mask & ~valid_mask:
        return False
    expected = _mask_elements(a_mask, p)
    if len(order) != len(expected) or sorted(order) != list(expected):
        return False
    total = sum(expected) % p
    seen = {0}
    partial = 0
    for index, value in enumerate(order):
        partial = (partial + value) % p
        final_zero_sum_return = (
            index == len(order) - 1 and total == 0 and partial == 0
        )
        if partial in seen and not final_zero_sum_return:
            return False
        seen.add(partial)
    return True


@njit
def _popcount(value: np.uint64) -> int:
    count = 0
    while value:
        value &= value - np.uint64(1)
        count += 1
    return count


@njit
def _canonical_mask_exact(mask: np.uint64, p: int) -> bool:
    """Independent exact orbit test; inverses are found by exhaustive scan."""
    universe = (np.uint64(1) << np.uint64(p)) - np.uint64(2)
    if mask & ~universe:
        return False
    size = _popcount(mask)
    if size == 0:
        return True
    original = np.empty(size, np.int16)
    position = 0
    for value in range(1, p):
        if (mask >> np.uint64(value)) & np.uint64(1):
            original[position] = value
            position += 1
    if original[0] != 1:
        return False

    scaled = np.empty(size, np.int16)
    for pivot_index in range(size):
        pivot = int(original[pivot_index])
        inverse = 0
        for candidate in range(1, p):
            if (pivot * candidate) % p == 1:
                inverse = candidate
                break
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
def _verify_block_exact(
    p: int,
    r: int,
    mode: int,
    b_masks: np.ndarray,
    orders: np.ndarray,
) -> np.ndarray:
    verdicts = np.ones(b_masks.size, np.uint8)
    universe = np.uint64((np.uint64(1) << np.uint64(p)) - np.uint64(2))
    for row in prange(b_masks.size):
        b_mask = b_masks[row]
        if _popcount(b_mask) != r or not _canonical_mask_exact(b_mask, p):
            verdicts[row] = 0
        a_mask = b_mask if mode == 0 else universe ^ b_mask
        expected_size = _popcount(a_mask)
        if orders.shape[1] != expected_size:
            verdicts[row] = 0

        total = 0
        for value in range(1, p):
            if (a_mask >> np.uint64(value)) & np.uint64(1):
                total = (total + value) % p

        used = np.zeros(p, np.uint8)
        seen = np.zeros(p, np.uint8)
        seen[0] = 1
        partial = 0
        for index in range(orders.shape[1]):
            value = int(orders[row, index])
            if (
                value < 1
                or value >= p
                or not ((a_mask >> np.uint64(value)) & np.uint64(1))
                or used[value]
            ):
                verdicts[row] = 0
            if 0 <= value < p:
                used[value] = 1
            partial = (partial + value) % p
            allowed_return = (
                index == orders.shape[1] - 1 and total == 0 and partial == 0
            )
            if seen[partial] and not allowed_return:
                verdicts[row] = 0
            seen[partial] = 1

        for value in range(1, p):
            expected = bool((a_mask >> np.uint64(value)) & np.uint64(1))
            if expected != bool(used[value]):
                verdicts[row] = 0
    return verdicts


def expected_blocks(max_r: int) -> Iterable[tuple[int, int]]:
    for r in range(max_r + 1):
        if r >= 1:
            yield r, 0
        if r <= FULL_MAX_R - 1:
            yield r, 1


def expected_domain_orbits(max_r: int) -> int:
    return sum(burnside_orbit_count(P, r) for r, _ in expected_blocks(max_r))


def _read_exact(handle: BinaryIO, size: int) -> bytes:
    data = handle.read(size)
    if len(data) != size:
        raise ValueError(f"truncated witness: wanted {size} bytes, got {len(data)}")
    return data


def verify_stream(
    handle: BinaryIO, expected_sha256: str | None = None
) -> tuple[int, int, str]:
    if _read_exact(handle, len(MAGIC)) != MAGIC:
        raise ValueError("wrong witness magic or format version")
    max_r = _read_exact(handle, 1)[0]
    if not 0 <= max_r <= FULL_MAX_R:
        raise ValueError(f"invalid max_r={max_r}")

    digest = hashlib.sha256()
    total_orbits = 0
    for expected_r, expected_mode in expected_blocks(max_r):
        r, mode, count = BLOCK_HEADER.unpack(_read_exact(handle, BLOCK_HEADER.size))
        if (r, mode) != (expected_r, expected_mode):
            raise ValueError(
                f"unexpected block {(r, mode)}; expected {(expected_r, expected_mode)}"
            )
        expected_count = burnside_orbit_count(P, r)
        if count != expected_count:
            raise ValueError(
                f"block {(r, mode)} has {count} records; expected {expected_count}"
            )

        order_size = r if mode == 0 else P - 1 - r
        record_size = 4 + order_size
        raw = _read_exact(handle, count * record_size)
        rows = np.frombuffer(raw, dtype=np.uint8).reshape(count, record_size)
        b_masks = (
            rows[:, 0].astype(np.uint64)
            | (rows[:, 1].astype(np.uint64) << np.uint64(8))
            | (rows[:, 2].astype(np.uint64) << np.uint64(16))
            | (rows[:, 3].astype(np.uint64) << np.uint64(24))
        )
        if np.unique(b_masks).size != count:
            raise ValueError(f"duplicate canonical representative in block {(r, mode)}")
        orders = np.ascontiguousarray(rows[:, 4:])
        verdicts = _verify_block_exact(P, r, mode, b_masks, orders)
        if not np.all(verdicts):
            failing = int(np.flatnonzero(verdicts == 0)[0])
            raise ValueError(
                f"invalid record {failing} in block {(r, mode)} "
                f"for B mask {int(b_masks[failing])}"
            )

        digest.update(bytes((r, mode)))
        digest.update(raw)
        total_orbits += count

    if handle.read(1):
        raise ValueError("trailing bytes after final witness block")

    expected_total = expected_domain_orbits(max_r)
    if total_orbits != expected_total:
        raise ValueError(f"verified {total_orbits} orbits; expected {expected_total}")
    hexdigest = digest.hexdigest()
    if max_r == FULL_MAX_R:
        if total_orbits != FULL_ORBIT_COUNT:
            raise ValueError(
                f"full run has {total_orbits} orbits; expected {FULL_ORBIT_COUNT}"
            )
        if hexdigest != FULL_SHA256:
            raise ValueError(
                f"full-run digest {hexdigest} does not match {FULL_SHA256}"
            )
    if expected_sha256 is not None and hexdigest != expected_sha256:
        raise ValueError(
            f"stream digest {hexdigest} does not match expected {expected_sha256}"
        )
    return max_r, total_orbits, hexdigest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("witness", type=Path, help="binary witness to verify")
    parser.add_argument(
        "--expect-sha256",
        help="also require this exact SHA-256 of the canonical record stream",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.expect_sha256 is not None:
        candidate = args.expect_sha256.lower()
        if len(candidate) != 64 or any(c not in "0123456789abcdef" for c in candidate):
            print("REJECTED: --expect-sha256 must be 64 hexadecimal characters")
            return 1
        args.expect_sha256 = candidate
    try:
        with args.witness.open("rb") as handle:
            max_r, orbits, digest = verify_stream(handle, args.expect_sha256)
    except (OSError, ValueError) as error:
        print(f"REJECTED: {error}")
        return 1
    print(f"VERIFIED max_r={max_r} orbits={orbits} sha256={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

