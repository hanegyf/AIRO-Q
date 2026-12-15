"""Read-once AND/OR formulas: Boolean evaluation, span-program construction, closed-form witnesses.

Construction rules (Karchmer-Wigderson; Reichardt-Spalek 2008 Sec. 4), for sub-programs P_k
that all use the same (global) variable set:

* literal ``x_i = b`` with weight ``a``:  d=1, t=(1), one vector (a) tagged ``(x_i = b)``.
* AND(P_1..P_r): direct sum.  Vectors of P_k are embedded in their own block of coordinates and
  the target is the concatenation (t_1, ..., t_r).  The target is in the span iff every t_k is.
* OR(P_1..P_r): first change the basis of each P_k (an invertible map, which leaves witness sizes
  unchanged) so that t_k = e_1, then *identify* the first coordinate of all P_k and keep the other
  coordinates separate.  The new target is e_1.  It is in the span iff some t_k is.

Closed-form witness sizes (derived by minimising a quadratic form; verified against the linear
algebra in ``core.py`` by the unit tests):

* leaf:  accepted -> w_plus = 1/a^2,   rejected -> w_minus = a^2
* OR:    accepted -> w_plus  = 1 / sum_k (1 / w_plus_k) over accepting children   ("parallel")
         rejected -> w_minus = sum_k w_minus_k                                     ("series")
* AND:   accepted -> w_plus  = sum_k w_plus_k                                      ("series")
         rejected -> w_minus = 1 / sum_k (1 / w_minus_k) over rejecting children   ("parallel")
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

import numpy as np

from .core import SpanProgram, all_inputs


# ---------------------------------------------------------------------------- tree nodes
@dataclass
class Leaf:
    var: int
    val: int = 1
    weight: float = 1.0

    def boolean(self, X: np.ndarray) -> np.ndarray:
        return X[:, self.var] == self.val

    def witness(self, X: np.ndarray):
        acc = self.boolean(X)
        wp = np.where(acc, 1.0 / self.weight**2, np.inf)
        wm = np.where(acc, np.inf, self.weight**2)
        return acc, wp, wm

    def leaves(self) -> list["Leaf"]:
        return [self]

    def to_span_program(self, n_vars: int) -> SpanProgram:
        return SpanProgram([[self.weight]], [1.0], [self.var], [self.val], n_vars)


@dataclass
class Or:
    children: list = field(default_factory=list)

    def __init__(self, *children):
        self.children = list(children)

    def boolean(self, X):
        out = np.zeros(X.shape[0], dtype=bool)
        for c in self.children:
            out |= c.boolean(X)
        return out

    def witness(self, X):
        res = [c.witness(X) for c in self.children]
        acc = np.zeros(X.shape[0], dtype=bool)
        inv = np.zeros(X.shape[0])
        wm = np.zeros(X.shape[0])
        for a, wp, wmk in res:
            acc |= a
            inv += np.where(a, 1.0 / wp, 0.0)
            wm += np.where(a, 0.0, wmk)
        with np.errstate(divide="ignore"):
            w_plus = np.where(acc, 1.0 / np.where(inv > 0, inv, 1.0), np.inf)
        w_minus = np.where(acc, np.inf, wm)
        return acc, w_plus, w_minus

    def leaves(self):
        return [lf for c in self.children for lf in c.leaves()]

    def to_span_program(self, n_vars: int) -> SpanProgram:
        return or_([c.to_span_program(n_vars) for c in self.children])


@dataclass
class And:
    children: list = field(default_factory=list)

    def __init__(self, *children):
        self.children = list(children)

    def boolean(self, X):
        out = np.ones(X.shape[0], dtype=bool)
        for c in self.children:
            out &= c.boolean(X)
        return out

    def witness(self, X):
        res = [c.witness(X) for c in self.children]
        acc = np.ones(X.shape[0], dtype=bool)
        wp = np.zeros(X.shape[0])
        inv = np.zeros(X.shape[0])
        anyrej = np.zeros(X.shape[0], dtype=bool)
        for a, wpk, wmk in res:
            acc &= a
            wp += np.where(a, wpk, 0.0)
            rej = ~a
            anyrej |= rej
            inv += np.where(rej, 1.0 / wmk, 0.0)
        w_plus = np.where(acc, wp, np.inf)
        with np.errstate(divide="ignore"):
            w_minus = np.where(anyrej, 1.0 / np.where(inv > 0, inv, 1.0), np.inf)
        return acc, w_plus, w_minus

    def leaves(self):
        return [lf for c in self.children for lf in c.leaves()]

    def to_span_program(self, n_vars: int) -> SpanProgram:
        return and_([c.to_span_program(n_vars) for c in self.children])


# ----------------------------------------------------------------- composition functions
def _basis_to_e1(t: np.ndarray) -> np.ndarray:
    """Invertible matrix M with M t = e_1 (Householder reflection, then rescale)."""
    d = t.shape[0]
    nt = np.linalg.norm(t)
    e1 = np.zeros(d)
    e1[0] = 1.0
    v = t / nt - e1
    if np.linalg.norm(v) < 1e-14:
        H = np.eye(d)
    else:
        v = v / np.linalg.norm(v)
        H = np.eye(d) - 2.0 * np.outer(v, v)  # H (t/nt) = e1
    return H / nt


def and_(progs: Sequence[SpanProgram]) -> SpanProgram:
    n_vars = progs[0].n_vars
    d = sum(p.d for p in progs)
    m = sum(p.m for p in progs)
    A = np.zeros((d, m))
    r = c = 0
    for p in progs:
        A[r : r + p.d, c : c + p.m] = p.A
        r += p.d
        c += p.m
    t = np.concatenate([p.t for p in progs])
    var = np.concatenate([p.var for p in progs])
    val = np.concatenate([p.val for p in progs])
    return SpanProgram(A, t, var, val, n_vars)


def or_(progs: Sequence[SpanProgram]) -> SpanProgram:
    n_vars = progs[0].n_vars
    parts = []
    for p in progs:
        M = _basis_to_e1(p.t)
        parts.append(M @ p.A)  # target is now e_1
    d = 1 + sum(P.shape[0] - 1 for P in parts)
    m = sum(P.shape[1] for P in parts)
    A = np.zeros((d, m))
    r = 1
    c = 0
    for P in parts:
        A[0, c : c + P.shape[1]] = P[0]
        k = P.shape[0] - 1
        if k:
            A[r : r + k, c : c + P.shape[1]] = P[1:]
            r += k
        c += P.shape[1]
    t = np.zeros(d)
    t[0] = 1.0
    var = np.concatenate([p.var for p in progs])
    val = np.concatenate([p.val for p in progs])
    return SpanProgram(A, t, var, val, n_vars)


def tree_witness_sizes(tree, n_vars: int):
    """Closed-form (W_plus, W_minus, W) of a formula tree by enumerating all inputs."""
    X = all_inputs(n_vars)
    acc, wp, wm = tree.witness(X)
    Wp = float(wp[acc].max()) if acc.any() else 0.0
    Wm = float(wm[~acc].max()) if (~acc).any() else 0.0
    return Wp, Wm, float(np.sqrt(Wp * Wm))


def or_of_copies(tree_factory, n_block_vars: int, M: int):
    """Explicit span program for OR_M composed with a block function on disjoint variables.

    ``tree_factory()`` returns a fresh formula tree on variables ``0..n_block_vars-1``.
    Returns the composed ``SpanProgram`` on ``M * n_block_vars`` variables.
    """
    n_total = M * n_block_vars
    blocks = [
        tree_factory().to_span_program(n_block_vars).relabel(j * n_block_vars, n_total)
        for j in range(M)
    ]
    return or_(blocks)
