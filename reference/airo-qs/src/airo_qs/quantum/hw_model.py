"""Regression models for transpiled circuit depth and two-qubit-gate count of the HVA circuit.

Fitted (experiments/fit_hw_model.py) on circuits that were actually transpiled with Qiskit to the basis {cx, rz, sx, x}
with all-to-all connectivity, then applied to every fragment of the dataset.  Form:

    y = a + b * L * n_bonds + c * L * n_sites + d * L * jw_span          (y = depth or number of cx)

n_bonds = hopping bonds of the fragment, jw_span = total Jordan-Wigner Z-string length of the hopping terms.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FEATURES = ("L_bonds", "L_sites", "L_span")


def design(n_bonds, n_sites, jw_span, L) -> np.ndarray:
    n_bonds, n_sites, jw_span = (np.asarray(v, float) for v in (n_bonds, n_sites, jw_span))
    return np.column_stack([np.ones_like(n_bonds), L * n_bonds, L * n_sites, L * jw_span])


def givens_state_prep_cost(n_sites, sector) -> tuple[float, float]:
    """ESTIMATED cost of preparing the mean-field Slater determinant (Givens-rotation network, Jiang et al. 2018):
    N (n - N) Givens rotations per spin species, 2 cx each; spin blocks act on disjoint qubits.  Not transpiled here.
    Returns (cx, depth upper bound in cx layers)."""
    n = float(n_sites)
    Na, Nb = sector
    per_spin = [N * (n - N) for N in (Na, Nb)]
    return 2.0 * sum(per_spin), 2.0 * max(per_spin)


def _parse_sector(s: str):
    a, b = s.strip("() ").split(",")
    return int(a), int(b)


def attach_hw_columns(df: pd.DataFrame, fit: dict, L: int) -> pd.DataFrame:
    """Add predicted transpiled depth and two-qubit-gate count of the full solver circuit
    (HVA layers: regression on transpiled circuits;  state preparation: estimated)."""
    X = design(df["n_bonds"], df["n_sites"], df["jw_span"], L)
    df = df.copy()
    init = [givens_state_prep_cost(n, _parse_sector(s)) for n, s in zip(df["n_sites"], df["sector_ed"])]
    df["cx_init"] = [c for c, _ in init]
    df["depth_init"] = [d for _, d in init]
    df["depth"] = np.maximum(X @ np.asarray(fit["depth"]["coef"]), 1.0) + df["depth_init"]
    df["n_cx"] = np.maximum(X @ np.asarray(fit["cx"]["coef"]), 1.0) + df["cx_init"]
    return df
