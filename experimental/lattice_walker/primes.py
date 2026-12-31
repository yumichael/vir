"""Fast Gaussian and Eisenstein prime classification over lattice windows.

Prime class codes stored in ``int8`` grids:
    0: composite, zero, or unit
    1: ramified prime (Gaussian N = 2, Eisenstein N = 3)
    2: inert prime (rational prime on unit rays)
    3: split prime (prime norm off unit rays)
"""

from __future__ import annotations

import numpy as np
from numba import njit, prange

PRIME_NONE = np.int8(0)
PRIME_RAMIFIED = np.int8(1)
PRIME_INERT = np.int8(2)
PRIME_SPLIT = np.int8(3)

# Switch from fast sieve lookup to deterministic uint64 Miller-Rabin above this norm.
DEFAULT_SIEVE_LIMIT = 50_000_000

# Deterministic Miller-Rabin bases for all 64-bit unsigned integers (Sinclair 2011).
_MR_BASES = np.array(
    [2, 325, 9375, 28178, 450775, 9780504, 1795265022],
    dtype=np.uint64,
)

_SMALL_PRIMES = np.array(
    [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53],
    dtype=np.uint64,
)


@njit(cache=False)
def _build_sieve(limit: int) -> np.ndarray:
    """Return a uint8 primality table of length ``limit + 1`` (1 = prime, 0 = not)."""
    is_prime = np.ones(limit + 1, dtype=np.uint8)
    is_prime[0] = 0
    if limit >= 1:
        is_prime[1] = 0
    if limit >= 4:
        is_prime[4::2] = 0
    p = 3
    while p * p <= limit:
        if is_prime[p]:
            is_prime[p * p :: 2 * p] = 0
        p += 2
    return is_prime


@njit(inline="always")
def _add_mod_u64(a: np.uint64, b: np.uint64, mod: np.uint64) -> np.uint64:
    if a >= mod - b:
        return a - (mod - b)
    return a + b


@njit(inline="always")
def _mul_mod_u64(a: np.uint64, b: np.uint64, mod: np.uint64) -> np.uint64:
    """Overflow-safe ``(a * b) % mod`` for arbitrary uint64 operands."""
    res = np.uint64(0)
    x = a % mod
    y = b % mod
    while y > 0:
        if y & np.uint64(1):
            res = _add_mod_u64(res, x, mod)
        x = _add_mod_u64(x, x, mod)
        y >>= np.uint64(1)
    return res


@njit(inline="always")
def _pow_mod_u64(base: np.uint64, exp: np.uint64, mod: np.uint64) -> np.uint64:
    res = np.uint64(1)
    x = base % mod
    e = exp
    while e > 0:
        if e & np.uint64(1):
            res = _mul_mod_u64(res, x, mod)
        x = _mul_mod_u64(x, x, mod)
        e >>= np.uint64(1)
    return res


@njit
def is_prime_u64(n: np.uint64) -> bool:
    """Deterministic primality test for any 64-bit unsigned integer."""
    if n < 2:
        return False
    for i in range(len(_SMALL_PRIMES)):
        p = _SMALL_PRIMES[i]
        if n == p:
            return True
        if n % p == 0:
            return False

    d = n - np.uint64(1)
    s = 0
    while (d & np.uint64(1)) == 0:
        d >>= np.uint64(1)
        s += 1

    n_minus_1 = n - np.uint64(1)
    for i in range(len(_MR_BASES)):
        a = _MR_BASES[i] % n
        if a == 0:
            continue
        x = _pow_mod_u64(a, d, n)
        if x == 1 or x == n_minus_1:
            continue
        composite = True
        for _ in range(s - 1):
            x = _mul_mod_u64(x, x, n)
            if x == n_minus_1:
                composite = False
                break
        if composite:
            return False
    return True


@njit(parallel=True)
def _classify_gaussian_sieve(a_min: int, b_min: int, width: int, height: int, sieve: np.ndarray) -> np.ndarray:
    out = np.zeros((height, width), dtype=np.int8)
    for iy in prange(height):
        b = b_min + iy
        b2 = b * b
        for ix in range(width):
            a = a_min + ix
            norm = a * a + b2
            if norm <= 1:
                continue
            if norm == 2:
                out[iy, ix] = PRIME_RAMIFIED
            elif a == 0 or b == 0:
                k = abs(b) if a == 0 else abs(a)
                if (k & 3) == 3 and sieve[k]:
                    out[iy, ix] = PRIME_INERT
            elif (norm & 1) == 1 and sieve[norm]:
                out[iy, ix] = PRIME_SPLIT
    return out


@njit(parallel=True)
def _classify_gaussian_mr(a_min: int, b_min: int, width: int, height: int) -> np.ndarray:
    out = np.zeros((height, width), dtype=np.int8)
    for iy in prange(height):
        b = b_min + iy
        ub = np.uint64(abs(b))
        b2 = ub * ub
        for ix in range(width):
            a = a_min + ix
            ua = np.uint64(abs(a))
            norm = ua * ua + b2
            if norm <= 1:
                continue
            if norm == 2:
                out[iy, ix] = PRIME_RAMIFIED
            elif a == 0 or b == 0:
                k = ub if a == 0 else ua
                if (k & np.uint64(3)) == 3 and is_prime_u64(k):
                    out[iy, ix] = PRIME_INERT
            elif (norm & np.uint64(1)) == 1 and is_prime_u64(norm):
                out[iy, ix] = PRIME_SPLIT
    return out


@njit(parallel=True)
def _classify_eisenstein_sieve(a_min: int, b_min: int, width: int, height: int, sieve: np.ndarray) -> np.ndarray:
    out = np.zeros((height, width), dtype=np.int8)
    for iy in prange(height):
        b = b_min + iy
        b2 = b * b
        for ix in range(width):
            a = a_min + ix
            norm = a * a - a * b + b2
            if norm <= 1:
                continue
            if norm == 3:
                out[iy, ix] = PRIME_RAMIFIED
            elif a == 0 or b == 0 or a == b:
                k = abs(b) if a == 0 else abs(a)
                if k % 3 == 2 and sieve[k]:
                    out[iy, ix] = PRIME_INERT
            elif norm % 3 != 0 and sieve[norm]:
                out[iy, ix] = PRIME_SPLIT
    return out


@njit(parallel=True)
def _classify_eisenstein_mr(a_min: int, b_min: int, width: int, height: int) -> np.ndarray:
    out = np.zeros((height, width), dtype=np.int8)
    for iy in prange(height):
        b = b_min + iy
        for ix in range(width):
            a = a_min + ix
            # Compute a^2 - a*b + b^2 safely in uint64:
            # equals |a|^2 + |b|^2 - |a||b| when sign(a) == sign(b), else |a|^2 + |b|^2 + |a||b|.
            ua = np.uint64(abs(a))
            ub = np.uint64(abs(b))
            if (a >= 0 and b >= 0) or (a <= 0 and b <= 0):
                norm = ua * ua + ub * ub - ua * ub
            else:
                norm = ua * ua + ub * ub + ua * ub
            if norm <= 1:
                continue
            if norm == 3:
                out[iy, ix] = PRIME_RAMIFIED
            elif a == 0 or b == 0 or a == b:
                k = ub if a == 0 else ua
                if k % np.uint64(3) == 2 and is_prime_u64(k):
                    out[iy, ix] = PRIME_INERT
            elif norm % np.uint64(3) != 0 and is_prime_u64(norm):
                out[iy, ix] = PRIME_SPLIT
    return out


def _max_window_norm(a_min: int, a_max: int, b_min: int, b_max: int, lattice: str) -> int:
    corners = (
        (a_min, b_min),
        (a_min, b_max),
        (a_max, b_min),
        (a_max, b_max),
    )
    if lattice == "gaussian":
        return max(a * a + b * b for a, b in corners)
    # Eisenstein norm a^2 - a*b + b^2 is convex, so its maximum on a rectangle occurs at a corner.
    return max(a * a - a * b + b * b for a, b in corners)


def build_prime_grid(
    a_min: int,
    a_max: int,
    b_min: int,
    b_max: int,
    *,
    lattice: str = "gaussian",
    sieve_limit: int = DEFAULT_SIEVE_LIMIT,
) -> np.ndarray:
    """Classify every lattice point in ``[a_min, a_max] x [b_min, b_max]``.

    Returns an ``int8`` array of shape ``(b_max - b_min + 1, a_max - a_min + 1)``
    indexed by ``[b - b_min, a - a_min]`` (so axis 0 increases with ``b``).
    """
    if lattice not in ("gaussian", "eisenstein"):
        raise ValueError(f"Unsupported lattice {lattice!r}; expected 'gaussian' or 'eisenstein'")
    if a_max < a_min or b_max < b_min:
        raise ValueError("Empty coordinate window")

    width = int(a_max - a_min + 1)
    height = int(b_max - b_min + 1)
    max_norm = _max_window_norm(a_min, a_max, b_min, b_max, lattice)

    if max_norm >= (1 << 64):
        raise OverflowError(
            f"Max norm {max_norm} exceeds uint64 range; keep |a|, |b| <= ~2.5e9 for fast uint64 primality."
        )

    if max_norm <= sieve_limit:
        sieve = _build_sieve(max(max_norm, 3))
        if lattice == "gaussian":
            return _classify_gaussian_sieve(int(a_min), int(b_min), width, height, sieve)
        return _classify_eisenstein_sieve(int(a_min), int(b_min), width, height, sieve)

    if lattice == "gaussian":
        return _classify_gaussian_mr(int(a_min), int(b_min), width, height)
    return _classify_eisenstein_mr(int(a_min), int(b_min), width, height)
