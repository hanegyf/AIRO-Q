"""First-order hardware-noise model for the VQE solver (an ASSUMPTION-based model, not a hardware measurement).

Global depolarising model.  If the circuit has n_cx two-qubit gates, each failing independently with probability p, the
whole circuit is replaced (with probability P = 1 - (1-p)^n_cx) by the fully depolarising channel.  Every non-identity
Pauli expectation value is then multiplied by (1 - P).  The energy of H = c_I * Identity + (non-identity Pauli terms) becomes

        E_noisy = c_I + (1 - P) * (E_vqe - c_I),

where c_I is the coefficient of the identity string in the Jordan-Wigner Pauli expansion of H:

        c_I = sum_i ( eps_i + U_i / 4 )          (eps_i = h_ii, the on-site energy of site i).

Single-qubit gate errors, readout errors, crosstalk and error mitigation are NOT modelled; the model is deliberately simple
and is used to compute how clean the device must be before sending a region to it beats the classical (UHF) answer.
"""
from __future__ import annotations

import numpy as np


def identity_coefficient(h: np.ndarray, U: np.ndarray) -> float:
    return float(np.sum(np.diag(h) + np.asarray(U) / 4.0))


def identity_coefficient_from_row(n_sites, chi_mean, U_mean, kappa: float) -> np.ndarray:
    """Same quantity from dataset columns: sum_i eps_i = -kappa * n * chi_mean,  sum_i U_i / 4 = n * U_mean / 4."""
    n = np.asarray(n_sites, float)
    return n * (-kappa * np.asarray(chi_mean, float) + np.asarray(U_mean, float) / 4.0)


def depolarising_weight(n_cx, p2q: float) -> np.ndarray:
    return 1.0 - (1.0 - p2q) ** np.asarray(n_cx, float)


def quantum_region_error(E_ed, E_c, c_I, n_cx, p2q: float, recovered: float = 1.0) -> np.ndarray:
    """Energy error (>= 0) of the quantum answer for a region, relative to exact diagonalisation.

    recovered = fraction of the correlation energy the ansatz captures noiselessly (1 = exact; r(L) from VQE calibration):
    E_vqe - E_ED = (1 - recovered) * E_c.
    """
    E_vqe_err = (1.0 - recovered) * np.asarray(E_c, float)
    E_vqe = np.asarray(E_ed, float) + E_vqe_err
    P = depolarising_weight(n_cx, p2q)
    return E_vqe_err + P * (np.asarray(c_I, float) - E_vqe)


def break_even_p2q(E_ed, E_c, c_I, n_cx, recovered: float = 1.0) -> np.ndarray:
    """Largest two-qubit error rate p* at which the quantum answer is still at least as accurate as the cheap (UHF)
    answer, i.e. quantum_region_error <= E_c.  NaN if the noiseless ansatz is already worse than UHF."""
    E_c = np.asarray(E_c, float)
    E_vqe_err = (1.0 - recovered) * E_c
    E_vqe = np.asarray(E_ed, float) + E_vqe_err
    room = E_c - E_vqe_err                                   # error budget left for noise
    gain = np.asarray(c_I, float) - E_vqe                    # error added per unit of P
    with np.errstate(divide="ignore", invalid="ignore"):
        P_star = np.where(room >= 0, room / gain, np.nan)
        p_star = 1.0 - (1.0 - np.clip(P_star, 0, 1)) ** (1.0 / np.asarray(n_cx, float))
    return np.where(np.isfinite(P_star), p_star, np.nan)
