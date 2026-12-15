"""Optimise the leaf weights of a formula span program (and points/scales of threshold programs).

Rescaling column j of A by a_j > 0 changes the witness sizes but not the function computed.
The optimum over *all* span programs equals the general adversary bound (Reichardt 2009, Thm 1.2);
here we minimise W = sqrt(W_plus W_minus) over the leaf weights of a fixed formula shape, which gives a
valid upper bound on min W(P) and hence on Adv-type query complexity.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize

from .formula import tree_witness_sizes
from .core import SpanProgram


def optimise_formula_weights(tree_builder, n_vars: int, n_leaves: int, seed: int = 0, restarts: int = 12):
    """Minimise W over positive leaf weights.  ``tree_builder(weights)`` returns a formula tree.

    The global scale is irrelevant (W is invariant), so only relative weights matter.
    Returns (best_weights, W_plus, W_minus, W).
    """
    rng = np.random.default_rng(seed)

    def objective(logw):
        w = np.exp(logw)
        _, _, W = tree_witness_sizes(tree_builder(w), n_vars)
        return W

    best = None
    starts = [np.zeros(n_leaves)] + [rng.normal(0, 0.7, n_leaves) for _ in range(restarts)]
    for x0 in starts:
        res = minimize(objective, x0, method="Nelder-Mead", options={"xatol": 1e-9, "fatol": 1e-12, "maxiter": 6000})
        res = minimize(objective, res.x, method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-13, "maxiter": 6000})
        if best is None or res.fun < best.fun:
            best = res
    w = np.exp(best.x)
    w = w / np.exp(np.mean(np.log(w)))  # fix the (irrelevant) global scale: geometric mean 1
    Wp, Wm, W = tree_witness_sizes(tree_builder(w), n_vars)
    return w, Wp, Wm, W


def optimise_threshold_program(n: int, k: int, seed: int = 0, restarts: int = 8):
    """Minimise W of the Vandermonde threshold program over evaluation points and column scales."""
    from .threshold import threshold_span_program

    rng = np.random.default_rng(seed)

    def objective(theta):
        pts = theta[:n]
        sc = np.exp(theta[n:])
        if len(set(np.round(pts, 9))) < n:
            return 1e6
        try:
            sp = threshold_span_program(n, k, pts, sc)
            return sp.witness_sizes()[2]
        except Exception:
            return 1e6

    base = np.arange(n, dtype=float) - (n - 1) / 2.0
    best = None
    for r in range(restarts):
        x0 = np.concatenate([base + rng.normal(0, 0.3 * (r > 0), n), rng.normal(0, 0.3 * (r > 0), n)])
        res = minimize(objective, x0, method="Nelder-Mead", options={"xatol": 1e-7, "fatol": 1e-10, "maxiter": 4000})
        if best is None or res.fun < best.fun:
            best = res
    pts = best.x[:n]
    sc = np.exp(best.x[n:])
    sp = threshold_span_program(n, k, pts, sc)
    return sp, sp.witness_sizes()
