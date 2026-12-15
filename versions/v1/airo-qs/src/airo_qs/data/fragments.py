"""Bond graph and partition of a structure into disjoint atomic fragments (the routing 'regions')."""
from __future__ import annotations

import numpy as np
from ase import Atoms
from ase.neighborlist import neighbor_list

from .elements import element_props


def reference_bond_length(sym_i: str, sym_j: str) -> float:
    """Reference nearest-neighbour distance of a pair: mean of the two elemental reference bond lengths."""
    return 0.5 * (element_props(sym_i)["nn_dist"] + element_props(sym_j)["nn_dist"])


def bond_graph(atoms: Atoms, factor: float):
    """Bonds (i, j, distance) with i<j and r <= factor * reference length; shortest periodic image kept per pair."""
    syms = atoms.get_chemical_symbols()
    cutoff = factor * max(element_props(s)["nn_dist"] for s in set(syms)) * 1.0001
    i, j, d = neighbor_list("ijd", atoms, cutoff)
    best: dict[tuple[int, int], float] = {}
    for a, b, r in zip(i, j, d):
        if a == b:
            continue
        key = (int(min(a, b)), int(max(a, b)))
        if r <= factor * reference_bond_length(syms[a], syms[b]) and (key not in best or r < best[key]):
            best[key] = float(r)
    return [(a, b, r) for (a, b), r in best.items()]


def coordination(n_atoms: int, bonds) -> np.ndarray:
    cn = np.zeros(n_atoms, dtype=int)
    for a, b, _ in bonds:
        cn[a] += 1
        cn[b] += 1
    return cn


def partition(atoms: Atoms, bonds, rng: np.random.Generator, size_probs: dict, min_size: int):
    """Greedy compact region growing into disjoint fragments.

    Atoms are visited in a random order; a fragment grows from its seed by repeatedly adding the unassigned bonded
    neighbour closest to the seed until the target size is reached (or no neighbour is left).  Fragments smaller than
    ``min_size`` are discarded (their atoms are not part of the benchmark; reported through ``n_covered``).
    """
    N = len(atoms)
    nbrs = [[] for _ in range(N)]
    for a, b, r in bonds:
        nbrs[a].append((b, r))
        nbrs[b].append((a, r))
    sizes = np.array(sorted(size_probs))
    probs = np.array([size_probs[s] for s in sizes], dtype=float)
    probs /= probs.sum()
    assigned = np.full(N, -1)
    frags = []
    pos = atoms.get_positions()
    cell = atoms.cell.array
    for seed in rng.permutation(N):
        if assigned[seed] >= 0:
            continue
        target = int(rng.choice(sizes, p=probs))
        members = [int(seed)]
        assigned[seed] = len(frags)
        while len(members) < target:
            cand = {}
            for m in members:
                for k, r in nbrs[m]:
                    if assigned[k] < 0:
                        # distance to the seed with minimum image convention (keeps clusters compact)
                        dv = pos[k] - pos[seed]
                        frac = np.linalg.solve(cell.T, dv)
                        frac -= np.round(frac)
                        cand[k] = min(cand.get(k, 1e9), float(np.linalg.norm(cell.T @ frac)))
            if not cand:
                break
            nxt = min(cand, key=lambda k: (cand[k], k))
            members.append(int(nxt))
            assigned[nxt] = len(frags)
        frags.append(members)
    kept = [f for f in frags if len(f) >= min_size]
    return kept, int(sum(len(f) for f in kept))
