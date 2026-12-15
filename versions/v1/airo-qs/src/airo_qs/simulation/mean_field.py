"""Unrestricted Hartree-Fock (UHF) for the fragment model: the cheap classical solver.

Mean-field decoupling of the on-site repulsion:  U_i n_{i up} n_{i dn} -> U_i (<n_{i dn}> n_{i up} + <n_{i up}> n_{i dn}).
(The Hubbard interaction has no exchange term between opposite spins.)

    F_up = h + diag(U * diag(P_dn)),   F_dn = h + diag(U * diag(P_up)),   E = Tr[(P_up+P_dn) h] + sum_i U_i P_up,ii P_dn,ii

The reported energy is that of the final *idempotent* single determinant, so by the variational principle it can never
lie below the exact energy of the same (N_up, N_dn) sector (this is why E_c = E_UHF - E_ED >= 0 up to rounding).
Several initial guesses (paramagnetic, ferromagnetic-like, random Neel-like patterns) are tried; the lowest energy wins.

Diagnostics used as cheap indicators (no extra solver run):
  * spin contamination per site  dS2/n = (N_dn - Tr[P_up P_dn]) / n   (zero for a spin-pure determinant)
  * HOMO-LUMO gap of the UHF Fock operators
"""
from __future__ import annotations

import time

import numpy as np

from .exact import sectors
from .model import FragmentModel


def _occupied_projector(F: np.ndarray, k: int):
    w, C = np.linalg.eigh(F)
    Co = C[:, :k]
    return Co @ Co.T, w


def _energy(h, U, Pa, Pb) -> float:
    return float(np.sum((Pa + Pb) * h) + np.sum(U * np.diag(Pa) * np.diag(Pb)))


def uhf_sector(h, U, Na, Nb, rng, n_guess=4, max_iter=200, tol=1e-8, damping=0.5):
    n = len(U)
    best = None
    iters_total = 0
    for g in range(n_guess):
        if g == 0:
            s = rng.normal(0.0, 1e-3, n)                    # paramagnetic start
        elif g == 1:
            s = np.ones(n)                                   # ferromagnetic-like start
        else:
            s = rng.choice([-1.0, 1.0], n)                   # random Neel-like patterns
        shift = 0.5 * float(np.mean(U)) * s
        Pa, wa = _occupied_projector(h + np.diag(shift), Na)
        Pb, wb = _occupied_projector(h - np.diag(shift), Nb)
        e_old = np.inf
        converged = False
        for it in range(1, max_iter + 1):
            Fa = h + np.diag(U * np.diag(Pb))
            Fb = h + np.diag(U * np.diag(Pa))
            Pa_new, wa = _occupied_projector(Fa, Na)
            Pb_new, wb = _occupied_projector(Fb, Nb)
            e_new = _energy(h, U, Pa_new, Pb_new)
            dP = max(np.abs(Pa_new - Pa).max(), np.abs(Pb_new - Pb).max())
            Pa = (1 - damping) * Pa + damping * Pa_new
            Pb = (1 - damping) * Pb + damping * Pb_new
            if abs(e_new - e_old) < tol and dP < 1e-6:
                converged = True
                break
            e_old = e_new
        iters_total += it
        Pa_f, wa_f = _occupied_projector(h + np.diag(U * np.diag(Pb)), Na)
        Pb_f, wb_f = _occupied_projector(h + np.diag(U * np.diag(Pa)), Nb)
        e_f = _energy(h, U, Pa_f, Pb_f)
        if best is None or e_f < best["E"]:
            best = {"E": e_f, "Pa": Pa_f, "Pb": Pb_f, "wa": wa_f, "wb": wb_f, "converged": converged}
    best["iters"] = iters_total
    return best


def _homo_lumo_gap(w, k):
    if 0 < k < len(w):
        return float(w[k] - w[k - 1])
    return np.inf


def uhf_ground(model: FragmentModel, scfg: dict, rng: np.random.Generator) -> dict:
    t0 = time.perf_counter()
    best = None
    iters = 0
    n = model.n
    for Na, Nb in sectors(model.N_el, n, scfg["max_spin_imbalance"]):
        res = uhf_sector(model.h, model.U, Na, Nb, rng, scfg["uhf_guesses"], scfg["uhf_max_iter"], scfg["uhf_tol"])
        iters += res["iters"]
        if best is None or res["E"] < best["E"]:
            best = dict(res, sector=(Na, Nb))
    Na, Nb = best["sector"]
    dS2 = float(Nb - np.sum(best["Pa"] * best["Pb"]))           # N_dn - Tr[P_up P_dn]
    gap = min(_homo_lumo_gap(best["wa"], Na), _homo_lumo_gap(best["wb"], Nb))
    return {
        "E": best["E"],
        "sector": best["sector"],
        "iters": iters,
        "flops_proxy": float(iters * 20 * n**3),               # ~ two eigh per iteration
        "time": time.perf_counter() - t0,
        "spin_contamination": max(dS2, 0.0),
        "gap": float(gap if np.isfinite(gap) else 10.0),
        "converged": bool(best["converged"]),
        "Pa": best["Pa"], "Pb": best["Pb"],                    # idempotent one-body density matrices of the determinant
    }


def occupied_orbitals(P: np.ndarray, k: int) -> np.ndarray:
    """Orthonormal occupied orbitals (n x k) of an idempotent projector P (eigenvectors with eigenvalue 1)."""
    w, C = np.linalg.eigh(P)
    return C[:, np.argsort(-w)[:k]]


def uhf_in_sector(model: FragmentModel, sector, scfg: dict, rng: np.random.Generator) -> dict:
    """Best UHF determinant with a prescribed (N_up, N_down) (used to initialise the quantum solver in that sector)."""
    Na, Nb = sector
    res = uhf_sector(model.h, model.U, Na, Nb, rng, scfg["uhf_guesses"], scfg["uhf_max_iter"], scfg["uhf_tol"])
    return {"E": res["E"], "Ca": occupied_orbitals(res["Pa"], Na), "Cb": occupied_orbitals(res["Pb"], Nb)}
