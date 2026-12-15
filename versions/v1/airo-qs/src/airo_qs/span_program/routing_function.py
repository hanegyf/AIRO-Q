"""The AIRO-QS routing function and its span program.

Variables (in this fixed order; bit k of an input index is variable k):

  0 I  mean-field *instability* indicator (UHF spin contamination is large)
  1 P  ML *prediction* says the region is critical
  2 C  strong electronic *correlation* (U/W large)
  3 S  large *strain*
  4 D  *defect* / disorder nearby
  5 U  ML *uncertainty* is large

  f(I,P,C,S,D,U) = I or P or ( C and (S or D or U) )

``boolean_f`` is an independent, plain-Python implementation used to test the span program.
"""
from __future__ import annotations

import numpy as np

from .core import SpanProgram, all_inputs
from .formula import And, Leaf, Or

VARS = ("I", "P", "C", "S", "D", "U")
IDX = {v: i for i, v in enumerate(VARS)}
N_VARS = len(VARS)


def boolean_f(bits) -> int:
    """Reference implementation of the routing rule (no linear algebra involved)."""
    I, P, C, S, D, U = (bool(b) for b in bits)
    return int(I or P or (C and (S or D or U)))


def boolean_f_array(X: np.ndarray) -> np.ndarray:
    X = np.asarray(X).astype(bool)
    I, P, C, S, D, U = (X[:, k] for k in range(6))
    return I | P | (C & (S | D | U))


def routing_tree(weights=None) -> Or:
    """Formula tree OR(I, P, AND(C, OR(S, D, U))) with optional leaf weights (dict or sequence)."""
    if weights is None:
        w = {v: 1.0 for v in VARS}
    elif isinstance(weights, dict):
        w = {v: float(weights.get(v, 1.0)) for v in VARS}
    else:
        w = {v: float(a) for v, a in zip(VARS, weights)}
    lf = {v: Leaf(IDX[v], 1, w[v]) for v in VARS}
    return Or(lf["I"], lf["P"], And(lf["C"], Or(lf["S"], lf["D"], lf["U"])))


def routing_span_program(weights=None) -> SpanProgram:
    sp = routing_tree(weights).to_span_program(N_VARS)
    return SpanProgram(sp.A, sp.t, sp.var, sp.val, sp.n_vars, VARS)


def truth_table() -> np.ndarray:
    return boolean_f_array(all_inputs(N_VARS))


def pattern_index(bits: np.ndarray) -> np.ndarray:
    """Map an (N, 6) 0/1 array to the integer index used by ``all_inputs`` (bit k = variable k)."""
    bits = np.asarray(bits).astype(np.int64)
    return (bits << np.arange(bits.shape[1])[None, :]).sum(axis=1)


# ---------------------------------------------------------------------------------------------- ablation variants
def boolean_f_noml_array(X: np.ndarray) -> np.ndarray:
    """Ablation: the same rule with the two ML bits (P, U) removed:  f'(I,C,S,D) = I or (C and (S or D))."""
    X = np.asarray(X).astype(bool)
    I, C, S, D = X[:, IDX["I"]], X[:, IDX["C"]], X[:, IDX["S"]], X[:, IDX["D"]]
    return I | (C & (S | D))


def routing_span_program_noml() -> SpanProgram:
    """Span program of f' (columns exist only for I, C, S, D; P and U are simply not read)."""
    lf = {v: Leaf(IDX[v], 1, 1.0) for v in VARS}
    sp = Or(lf["I"], And(lf["C"], Or(lf["S"], lf["D"]))).to_span_program(N_VARS)
    return SpanProgram(sp.A, sp.t, sp.var, sp.val, sp.n_vars, VARS)
