"""One-orbital-per-atom Hubbard-type model Hamiltonian of an atomic fragment.

    H = sum_{i,s} eps_i n_{is}  -  sum_{<ij>,s} t_ij (c+_{is} c_{js} + h.c.)  +  sum_i U_i n_{i,up} n_{i,dn}

* eps_i = -kappa * chi_i            (Pauling electronegativity chi; more electronegative -> lower level)
* t_ij  = t0 * (d_ref(ij) / r_ij)^p (Harrison-type r^-p d-d scaling, p = 5; d_ref = mean elemental NN distance)
* U_i   = U0 * g(species)           (g = 1 for 3d, 0.7 for 4d, 0.55 for 5d, 0.45 for sp metals: relative localisation)
* electrons: N_el = round(sum_i nu_i), nu_i = clip(n_valence_i / 5, 0.1, 1.9)

This is a documented *reduced model*: parameters are not fitted to DFT.  See docs/DESIGN.md section 2.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..data.elements import element_props
from ..data.fragments import reference_bond_length


@dataclass
class FragmentModel:
    symbols: list
    h: np.ndarray             # (n, n) one-body matrix: eps on the diagonal, -t_ij off the diagonal
    U: np.ndarray             # (n,)
    N_el: int
    bonds: list               # (i, j, r, t)

    @property
    def n(self) -> int:
        return len(self.symbols)


def species_U(sym: str, mcfg: dict) -> float:
    p = element_props(sym)
    if 3 <= p["group"] <= 12 and p["period"] in (4, 5, 6):
        g = mcfg["U_period_factor"][p["period"]]
    else:
        g = mcfg["U_sp_factor"]
    return mcfg["U0"] * g


def species_filling(sym: str, mcfg: dict) -> float:
    lo, hi = mcfg["filling_clip"]
    return float(np.clip(element_props(sym)["nval"] / mcfg["filling_divisor"], lo, hi))


def hopping(r: float, sym_i: str, sym_j: str, mcfg: dict) -> float:
    return mcfg["t0"] * (reference_bond_length(sym_i, sym_j) / r) ** mcfg["hop_exponent"]


def build_fragment_model(symbols: list, pair_dist: dict, mcfg: dict) -> FragmentModel:
    """``pair_dist[(a, b)]`` (local indices a<b) holds the distance of every bonded pair of the fragment."""
    n = len(symbols)
    h = np.zeros((n, n))
    bonds = []
    for (a, b), r in pair_dist.items():
        t = hopping(r, symbols[a], symbols[b], mcfg)
        h[a, b] = h[b, a] = -t
        bonds.append((a, b, float(r), float(t)))
    for i, s in enumerate(symbols):
        h[i, i] = -mcfg["kappa"] * element_props(s)["chi"]
    U = np.array([species_U(s, mcfg) for s in symbols])
    N_el = int(round(sum(species_filling(s, mcfg) for s in symbols)))
    N_el = int(np.clip(N_el, 1, 2 * n - 1))
    return FragmentModel(list(symbols), h, U, N_el, bonds)
