"""Span programs for threshold ("k-of-n vote") functions, which are NOT read-once formulas.

THR_k^n(x) = 1  iff  at least k of the n input bits are 1.

Construction (Karchmer-Wigderson 1993; equivalent to Shamir secret sharing): pick distinct reals
a_1..a_n, let the vector for variable i be  v_i = (1, a_i, a_i^2, ..., a_i^{k-1}) in R^k, tagged
``(x_i = 1)``, and let the target be  t = e_k = (0,...,0,1).

* Any k distinct Vandermonde vectors are linearly independent, so they span R^k and contain t.
* Fewer than k Vandermonde vectors cannot contain t: a combination sum_i c_i v_i = e_k would need
  sum_i c_i a_i^j = 0 for j = 0..k-2 (a square, invertible Vandermonde system when at most k-1
  points are present, forcing c = 0) and sum_i c_i a_i^{k-1} = 1, contradiction.
"""
from __future__ import annotations

import numpy as np

from .core import SpanProgram


def threshold_span_program(n: int, k: int, points=None, scales=None) -> SpanProgram:
    if not (1 <= k <= n):
        raise ValueError("need 1 <= k <= n")
    pts = np.arange(n, dtype=float) - (n - 1) / 2.0 if points is None else np.asarray(points, float)
    if len(set(np.round(pts, 12))) != n:
        raise ValueError("evaluation points must be distinct")
    A = np.vander(pts, N=k, increasing=True).T  # (k, n); column i = (1, a_i, ..., a_i^{k-1})
    if scales is not None:
        A = A * np.asarray(scales, float)[None, :]
    t = np.zeros(k)
    t[-1] = 1.0
    return SpanProgram(A, t, np.arange(n), np.ones(n, dtype=int), n)


def threshold_truth_table(n: int, k: int) -> np.ndarray:
    k_arr = np.arange(2**n)
    ones = np.array([bin(v).count("1") for v in k_arr])
    return ones >= k
