"""General (negative-weight) adversary bound Adv^±(f) of a Boolean function, computed by SDP.

Dual form (Reichardt 2009; Lee-Mittal-Reichardt-Spalek-Szegedy 2011, Eq. (3.1)):

    Adv^±(f) = min_{ |v_{x,i}> }  max_x  sum_i || |v_{x,i}> ||^2
               subject to  sum_{i : x_i != y_i} <v_{x,i}|v_{y,i}> = 1   for every pair with f(x) != f(y).

Write G_i[x,y] = <v_{x,i}|v_{y,i}>; the G_i are exactly the positive-semidefinite (Gram) matrices, so this is an SDP.
(The source states the vectors separately for the two sides of the bipartite pair structure; any PSD Gram
matrix on the whole domain restricts to such a solution and vice versa, so the two forms are equivalent.)

Known values used to test this code: Adv^±(OR_n) = Adv^±(AND_n) = sqrt(n); Adv^±(PARITY_n) = n;
Adv^±(MAJ_3) = 2 (Reichardt-Spalek 2008, Claims 4.9-4.11).

Relation to quantum query complexity: Q(f) = Theta(Adv^±(f)) (Lee et al. 2011, Thm 1.1); the lower bound is
Q_eps(f) >= (1 - 2 sqrt(eps (1-eps))) / 2 * Adv^±(f) (Hoyer-Lee-Spalek 2007, Thm 2).
"""
from __future__ import annotations

import cvxpy as cp
import numpy as np
import scipy.sparse as sp

from .core import all_inputs


def adversary_bound(tt, n: int, solver: str = "CLARABEL", verbose: bool = False) -> float:
    tt = np.asarray(tt, dtype=bool)
    N = 2**n
    X = all_inputs(n)
    zeros = np.flatnonzero(~tt)
    ones = np.flatnonzero(tt)
    if zeros.size == 0 or ones.size == 0:
        return 0.0
    pairs = [(x, y) for x in zeros for y in ones]
    P = len(pairs)
    G = [cp.Variable((N, N), PSD=True) for _ in range(n)]
    t = cp.Variable()
    cons = []
    # objective constraints: sum_i G_i[x,x] <= t
    diag = sum(cp.diag(G[i]) for i in range(n))
    cons.append(diag <= t)
    # pair constraints, written with sparse selectors on the column-major vectorisation of G_i
    expr = 0
    for i in range(n):
        rows, cols = [], []
        for p, (x, y) in enumerate(pairs):
            if X[x, i] != X[y, i]:
                rows.append(p)
                cols.append(y * N + x)  # column-major index of entry (x, y)
        S = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(P, N * N))
        expr = expr + S @ cp.vec(G[i], order="F")
    cons.append(expr == 1)
    prob = cp.Problem(cp.Minimize(t), cons)
    prob.solve(solver=solver, verbose=verbose)
    if prob.status not in ("optimal", "optimal_inaccurate"):
        raise RuntimeError(f"SDP failed: {prob.status}")
    return float(prob.value)


def quantum_lower_bound(adv: float, eps: float = 1 / 3) -> float:
    """Hoyer-Lee-Spalek lower bound on queries for a Boolean function with error eps."""
    return (1 - 2 * np.sqrt(eps * (1 - eps))) / 2 * adv
