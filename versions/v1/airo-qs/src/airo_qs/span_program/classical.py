"""Classical query-complexity measures of a small Boolean function (brute force, n <= ~8).

* ``decision_tree_depth``  D(f): worst-case number of bit reads of the best deterministic adaptive algorithm.
* ``certificate_complexity`` C_0(f), C_1(f), C(f): smallest sets of bits that prove the value.
* ``sensitivity`` / ``block_sensitivity``: standard lower-bound measures.
* ``optimal_expected_cost``: minimum *expected* weighted number of bit reads of an adaptive decision tree under
  a given input distribution (exact dynamic programming over subcubes).

Randomised query complexity R(f) is not computed exactly; certificate complexity and block sensitivity are
standard lower bounds for R(f) (block sensitivity bounds R from below up to constants), see Buhrman-de Wolf 2002.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import combinations

import numpy as np


def _bits(k: int, n: int):
    return tuple((k >> i) & 1 for i in range(n))


def decision_tree_depth(tt: np.ndarray, n: int) -> int:
    tt = np.asarray(tt, dtype=bool)

    @lru_cache(maxsize=None)
    def depth(fixed_mask: int, fixed_val: int) -> int:
        vals = {bool(tt[k]) for k in range(2**n) if (k & fixed_mask) == fixed_val}
        if len(vals) <= 1:
            return 0
        best = n + 1
        for j in range(n):
            if fixed_mask >> j & 1:
                continue
            d0 = depth(fixed_mask | (1 << j), fixed_val)
            d1 = depth(fixed_mask | (1 << j), fixed_val | (1 << j))
            best = min(best, 1 + max(d0, d1))
        return best

    return depth(0, 0)


def certificate_sizes(tt: np.ndarray, n: int):
    """Array of the minimal certificate size for every input x."""
    tt = np.asarray(tt, dtype=bool)
    N = 2**n
    sizes = np.zeros(N, dtype=int)
    for x in range(N):
        found = False
        for r in range(n + 1):
            for S in combinations(range(n), r):
                mask = sum(1 << j for j in S)
                if all(tt[y] == tt[x] for y in range(N) if (y & mask) == (x & mask)):
                    sizes[x] = r
                    found = True
                    break
            if found:
                break
    return sizes


def certificate_complexity(tt: np.ndarray, n: int):
    tt = np.asarray(tt, dtype=bool)
    sz = certificate_sizes(tt, n)
    c1 = int(sz[tt].max()) if tt.any() else 0
    c0 = int(sz[~tt].max()) if (~tt).any() else 0
    return c0, c1, max(c0, c1)


def sensitivity(tt: np.ndarray, n: int) -> int:
    tt = np.asarray(tt, dtype=bool)
    best = 0
    for x in range(2**n):
        s = sum(tt[x ^ (1 << i)] != tt[x] for i in range(n))
        best = max(best, int(s))
    return best


def block_sensitivity(tt: np.ndarray, n: int) -> int:
    tt = np.asarray(tt, dtype=bool)
    best = 0
    for x in range(2**n):
        blocks = []
        for B in range(1, 2**n):
            if tt[x ^ B] != tt[x]:
                blocks.append(B)
        # keep only inclusion-minimal sensitive blocks (a disjoint family can always use minimal ones)
        minimal = [B for B in blocks if not any((C & B) == C and C != B for C in blocks)]
        # exact maximum set of pairwise disjoint blocks via recursion (tiny sizes)
        def pack(avail, used):
            m = 0
            for idx, B in enumerate(avail):
                if B & used == 0:
                    m = max(m, 1 + pack(avail[idx + 1 :], used | B))
            return m

        best = max(best, pack(minimal, 0))
    return best


def optimal_expected_cost(tt: np.ndarray, n: int, probs: np.ndarray, costs=None) -> float:
    """Minimum expected total cost of reading bits adaptively until f is determined.

    ``probs[k]`` is the probability of input k (bit i of k = variable i).  ``costs[j]`` is the cost of reading
    variable j (default 1).  The tree must be correct on every input in the subcube it stops at (worst-case
    correctness), not only on inputs of positive probability.
    """
    tt = np.asarray(tt, dtype=bool)
    probs = np.asarray(probs, dtype=float)
    probs = probs / probs.sum()
    costs = np.ones(n) if costs is None else np.asarray(costs, dtype=float)

    @lru_cache(maxsize=None)
    def cube_prob(fixed_mask, fixed_val):
        return float(sum(probs[k] for k in range(2**n) if (k & fixed_mask) == fixed_val))

    @lru_cache(maxsize=None)
    def cost(fixed_mask, fixed_val):
        vals = {bool(tt[k]) for k in range(2**n) if (k & fixed_mask) == fixed_val}
        if len(vals) <= 1:
            return 0.0
        pc = cube_prob(fixed_mask, fixed_val)
        if pc <= 0:
            return 0.0
        best = np.inf
        for j in range(n):
            if fixed_mask >> j & 1:
                continue
            p1 = cube_prob(fixed_mask | (1 << j), fixed_val | (1 << j)) / pc
            e = costs[j] + (1 - p1) * cost(fixed_mask | (1 << j), fixed_val) + p1 * cost(
                fixed_mask | (1 << j), fixed_val | (1 << j)
            )
            best = min(best, e)
        return best

    return float(cost(0, 0))
