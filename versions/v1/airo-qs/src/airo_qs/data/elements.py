"""Element properties.  Sources: ASE reference states (experimental lattice data) and `mendeleev` (Pauling
electronegativity, valence-electron count, period/group).  Nothing here is hand-typed."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from ase.data import atomic_numbers, reference_states


@lru_cache(maxsize=None)
def _mend(sym: str):
    from mendeleev import element

    return element(sym)


@lru_cache(maxsize=None)
def element_props(sym: str) -> dict:
    e = _mend(sym)
    ref = reference_states[atomic_numbers[sym]]
    kind, a = ref["symmetry"], float(ref["a"])
    if kind == "fcc":
        nn, vol = a / np.sqrt(2), a**3 / 4
    elif kind == "bcc":
        nn, vol = a * np.sqrt(3) / 2, a**3 / 2
    elif kind == "hcp":
        c = float(ref["c/a"]) * a
        nn = min(a, float(np.sqrt(a**2 / 3 + c**2 / 4)))
        vol = np.sqrt(3) / 4 * a**2 * c
    else:  # pragma: no cover - not used by the chemical systems in the configs
        raise ValueError(f"unsupported reference structure {kind} for {sym}")
    return {
        "symbol": sym,
        "Z": atomic_numbers[sym],
        "chi": float(e.en_pauling),
        "nval": int(e.nvalence()),
        "period": int(e.period),
        "group": int(e.group_id) if e.group_id is not None else -1,
        "ref_structure": kind,
        "nn_dist": float(nn),
        "vol_atom": float(vol),
    }


def is_transition_metal(sym: str) -> bool:
    p = element_props(sym)
    return 3 <= p["group"] <= 12 and p["period"] in (4, 5, 6)
