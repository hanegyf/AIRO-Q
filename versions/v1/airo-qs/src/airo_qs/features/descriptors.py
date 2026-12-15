"""Region descriptors.

Three groups (kept separate on purpose, because the routers and ML models may use different groups):

STRUCT_FEATURES   geometry / chemistry / condition descriptors (no electronic-structure calculation at all)
ONE_BODY_FEATURES one small diagonalisation of the non-interacting fragment matrix (bandwidth, U/W, one-body gap)
UHF_FEATURES      diagnostics of the cheap mean-field solve that the classical-only baseline runs anyway
"""
from __future__ import annotations

import numpy as np

from ..data.elements import element_props
from ..data.fragments import reference_bond_length
from ..simulation.model import FragmentModel, species_filling

STRUCT_FEATURES = [
    "n_sites", "n_bonds", "mean_degree", "n_triangles",
    "chi_mean", "chi_std", "chi_range", "filling", "U_mean", "U_std", "U_range",
    "t_mean", "t_max", "t_min", "t_std",
    "strain_mean", "strain_absmax", "strain_std",
    "cn_mean", "cn_deficit_sum", "cn_deficit_max", "unlike_frac",
    "T", "sigma_T", "strain_h", "strain_s", "vac_frac", "swap_frac",
]
ONE_BODY_FEATURES = ["bandwidth", "U_over_W", "corr_index", "one_body_gap"]
UHF_FEATURES = ["spin_contamination", "uhf_gap"]


def struct_features(model: FragmentModel, members, cn_actual, cn_ideal_orig, kept_orig, neighbors_species, ctx: dict) -> dict:
    """Structure-only descriptors of a fragment.

    ``members`` indexes the (perturbed) atoms; ``cn_actual`` is the bond count of each perturbed atom in the whole
    material; ``cn_ideal_orig`` the pristine bond count by original index and ``kept_orig`` maps perturbed -> original
    index; ``neighbors_species[i]`` lists the species bonded to atom i.
    """
    n = model.n
    chi = np.array([element_props(s)["chi"] for s in model.symbols])
    U = model.U
    ts = np.array([b[3] for b in model.bonds]) if model.bonds else np.zeros(1)
    strain = np.array([b[2] / reference_bond_length(model.symbols[b[0]], model.symbols[b[1]]) - 1.0 for b in model.bonds]) \
        if model.bonds else np.zeros(1)
    adj = np.zeros((n, n), dtype=int)
    for a, b, _, _ in model.bonds:
        adj[a, b] = adj[b, a] = 1
    n_tri = int(np.trace(np.linalg.matrix_power(adj, 3)) // 6)
    cn = np.array([cn_actual[m] for m in members], dtype=float)
    cn0 = np.array([cn_ideal_orig[kept_orig[m]] for m in members], dtype=float)
    deficit = np.clip(cn0 - cn, 0, None)
    unlike = []
    for m, s in zip(members, model.symbols):
        nb = neighbors_species[m]
        unlike.append(np.mean([x != s for x in nb]) if nb else 0.0)
    f = {
        "n_sites": n, "n_bonds": len(model.bonds), "mean_degree": 2 * len(model.bonds) / n, "n_triangles": n_tri,
        "chi_mean": chi.mean(), "chi_std": chi.std(), "chi_range": np.ptp(chi),
        "filling": model.N_el / n, "U_mean": U.mean(), "U_std": U.std(), "U_range": np.ptp(U),
        "t_mean": ts.mean(), "t_max": ts.max(), "t_min": ts.min(), "t_std": ts.std(),
        "strain_mean": strain.mean(), "strain_absmax": np.abs(strain).max(), "strain_std": strain.std(),
        "cn_mean": cn.mean(), "cn_deficit_sum": deficit.sum(), "cn_deficit_max": deficit.max(),
        "unlike_frac": float(np.mean(unlike)),
    }
    f.update({k: ctx[k] for k in ("T", "sigma_T", "strain_h", "strain_s", "vac_frac", "swap_frac")})
    return {k: float(v) for k, v in f.items()}


def one_body_features(model: FragmentModel) -> dict:
    w = np.linalg.eigvalsh(model.h)
    W = float(w[-1] - w[0])
    k = model.N_el // 2                                   # spin-degenerate filling of the non-interacting problem
    gap = float(w[k] - w[k - 1]) if 0 < k < len(w) else 0.0
    u_over_w = float(model.U.mean() / max(W, 1e-6))
    nu = model.N_el / model.n                                 # electrons per site; 1 = half filling
    half_filling_weight = max(0.0, 1.0 - abs(nu - 1.0))      # correlation effects are strongest near half filling
    return {"bandwidth": W, "U_over_W": u_over_w, "corr_index": u_over_w * half_filling_weight, "one_body_gap": gap}


def uhf_features(uhf: dict, n: int) -> dict:
    return {"spin_contamination": uhf["spin_contamination"] / n, "uhf_gap": uhf["gap"]}
