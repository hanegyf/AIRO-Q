"""Span programs over the reals: definition, acceptance, witnesses, witness sizes.

Definitions (Karchmer-Wigderson 1993; Reichardt 2009, Def. 2.1 and 2.3):

* A span program P on n Boolean variables has a target vector ``t`` in R^d and input
  vectors ``v_1..v_m`` in R^d (the columns of ``A``).  Column ``j`` carries a literal
  ``(x_{var[j]} = val[j])``; a column with ``var[j] = -1`` is a *free* vector that is always
  available.  On input ``x`` the *available* columns are those whose literal is true.
* P accepts x iff ``t`` lies in the span of the available columns.
* Positive witness (x accepted): ``w`` supported on available columns with ``A w = t``.
  Size ``w_plus(x) = min ||w||^2``.
* Negative witness (x rejected): a row vector ``omega`` with ``omega v = 0`` for every
  available ``v`` and ``omega t = 1``.  Size ``w_minus(x) = min ||omega A||^2``.
* ``W_plus = max over accepted x``, ``W_minus = max over rejected x`` and the witness size
  ``W(P) = sqrt(W_plus * W_minus)`` (the best value of Reichardt's ``max(W_plus, W_minus)``
  over rescalings of the target, so it is invariant to scaling ``t``).

Everything here is exact linear algebra (SVD / eigendecomposition); nothing is estimated.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

TOL = 1e-9


def all_inputs(n: int) -> np.ndarray:
    """All 2^n inputs as an array of shape (2^n, n); row k has x_i = (k >> i) & 1."""
    k = np.arange(2**n)
    return ((k[:, None] >> np.arange(n)[None, :]) & 1).astype(np.int8)


@dataclass(frozen=True)
class SpanProgram:
    A: np.ndarray            # (d, m) input vectors as columns
    t: np.ndarray            # (d,) target vector
    var: np.ndarray          # (m,) variable index of each column; -1 = free vector
    val: np.ndarray          # (m,) bit value that makes the column available
    n_vars: int
    names: tuple[str, ...] = ()

    def __post_init__(self):
        A = np.atleast_2d(np.asarray(self.A, dtype=float))
        t = np.asarray(self.t, dtype=float).reshape(-1)
        var = np.asarray(self.var, dtype=int).reshape(-1)
        val = np.asarray(self.val, dtype=int).reshape(-1)
        if A.shape[0] != t.shape[0]:
            raise ValueError("A and t have incompatible dimensions")
        if A.shape[1] != var.shape[0] or var.shape != val.shape:
            raise ValueError("var/val must have one entry per column of A")
        if np.linalg.norm(t) == 0:
            raise ValueError("target vector must be nonzero")
        if var.size and (var.max() >= self.n_vars):
            raise ValueError("variable index out of range")
        object.__setattr__(self, "A", A)
        object.__setattr__(self, "t", t)
        object.__setattr__(self, "var", var)
        object.__setattr__(self, "val", val)

    # ------------------------------------------------------------------ shape
    @property
    def d(self) -> int:
        return self.A.shape[0]

    @property
    def m(self) -> int:
        return self.A.shape[1]

    # ---------------------------------------------------------- availability
    def available_mask(self, x) -> np.ndarray:
        x = np.asarray(x, dtype=int)
        free = self.var < 0
        idx = np.where(free, 0, self.var)
        return free | (x[idx] == self.val)

    # ------------------------------------------------------------ acceptance
    def accepts(self, x) -> bool:
        mask = self.available_mask(x)
        Ax = self.A[:, mask]
        if Ax.shape[1] == 0:
            return False
        w, *_ = np.linalg.lstsq(Ax, self.t, rcond=None)
        return bool(np.linalg.norm(Ax @ w - self.t) <= 1e-8 * max(1.0, np.linalg.norm(self.t)))

    # ------------------------------------------------------ positive witness
    def positive_witness(self, x):
        """Minimum-norm positive witness (full length m, zeros on unavailable columns).

        Returns ``(w, size)`` or ``None`` if x is rejected.
        """
        mask = self.available_mask(x)
        Ax = self.A[:, mask]
        if Ax.shape[1] == 0:
            return None
        ws, *_ = np.linalg.lstsq(Ax, self.t, rcond=None)  # minimum-norm least squares
        if np.linalg.norm(Ax @ ws - self.t) > 1e-8 * max(1.0, np.linalg.norm(self.t)):
            return None
        w = np.zeros(self.m)
        w[mask] = ws
        return w, float(w @ w)

    # ------------------------------------------------------ negative witness
    def negative_witness(self, x):
        """Minimum-size negative witness ``omega`` (length d) and its size.

        Solves  min ||omega A||^2  s.t.  omega A_x = 0,  omega t = 1  in closed form:
        write omega^T = N z with N an orthonormal basis of the left null space of A_x;
        then the problem is  min z^T M z  s.t.  s^T z = 1  with M = N^T B B^T N (B = unavailable
        columns) and s = N^T t.  Returns ``None`` if x is accepted.
        """
        mask = self.available_mask(x)
        Ax = self.A[:, mask]
        if Ax.shape[1]:
            U, S, _ = np.linalg.svd(Ax, full_matrices=True)
            r = int((S > TOL * max(1.0, S[0])).sum())
            N = U[:, r:]
        else:
            N = np.eye(self.d)
        s = N.T @ self.t
        if N.shape[1] == 0 or np.linalg.norm(s) <= 1e-8 * max(1.0, np.linalg.norm(self.t)):
            return None  # t is in the span of the available vectors -> accepted
        B = self.A[:, ~mask]
        G = N.T @ B
        M = G @ G.T
        lam, Q = np.linalg.eigh(M)
        sq = Q.T @ s
        null = lam <= 1e-10 * max(1.0, lam.max() if lam.size else 1.0)
        if np.any(np.abs(sq[null]) > 1e-10):
            # a zero-cost direction exists: t is outside the span of ALL columns
            z = Q[:, null] @ sq[null]
            z = z / (s @ z)
            size = 0.0
        else:
            z = Q[:, ~null] @ (sq[~null] / lam[~null])
            denom = float(s @ z)
            z = z / denom
            size = 1.0 / denom
        omega = N @ z
        return omega, float(size)

    # ----------------------------------------------------------- full tables
    def witness_table(self):
        """Evaluate every input.  Returns dict of arrays over the 2^n inputs.

        ``accept`` (bool), ``w_plus`` (inf when rejected), ``w_minus`` (inf when accepted).
        """
        X = all_inputs(self.n_vars)
        N = X.shape[0]
        acc = np.zeros(N, dtype=bool)
        wp = np.full(N, np.inf)
        wm = np.full(N, np.inf)
        for k in range(N):
            pw = self.positive_witness(X[k])
            if pw is not None:
                acc[k] = True
                wp[k] = pw[1]
            else:
                nw = self.negative_witness(X[k])
                wm[k] = nw[1] if nw is not None else np.inf
        return {"X": X, "accept": acc, "w_plus": wp, "w_minus": wm}

    def witness_sizes(self):
        """(W_plus, W_minus, W) with W = sqrt(W_plus * W_minus)."""
        tab = self.witness_table()
        Wp = float(np.max(tab["w_plus"][tab["accept"]])) if tab["accept"].any() else 0.0
        rej = ~tab["accept"]
        Wm = float(np.max(tab["w_minus"][rej])) if rej.any() else 0.0
        return Wp, Wm, float(np.sqrt(Wp * Wm))

    # ------------------------------------------------------------ utilities
    def rescale_columns(self, a) -> "SpanProgram":
        """Scale column j by a_j > 0 (the 'weights' of the program)."""
        a = np.asarray(a, dtype=float)
        return SpanProgram(self.A * a[None, :], self.t, self.var, self.val, self.n_vars, self.names)

    def transform_space(self, M) -> "SpanProgram":
        """Apply an invertible linear map to the vector space; witness sizes are unchanged."""
        M = np.asarray(M, dtype=float)
        return SpanProgram(M @ self.A, M @ self.t, self.var, self.val, self.n_vars, self.names)

    def relabel(self, offset: int, n_total: int) -> "SpanProgram":
        """Shift variable indices by ``offset`` inside a larger variable set of size ``n_total``."""
        var = np.where(self.var >= 0, self.var + offset, -1)
        names = tuple(f"{nm}" for nm in self.names) if self.names else ()
        return SpanProgram(self.A, self.t, var, self.val, n_total, names)

    def truth_table(self) -> np.ndarray:
        X = all_inputs(self.n_vars)
        return np.array([self.accepts(x) for x in X], dtype=bool)
