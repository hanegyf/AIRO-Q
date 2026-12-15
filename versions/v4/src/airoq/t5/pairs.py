import numpy as np
from airo_qs.data.dataset import fragment_models
from airo_qs.data.fragments import bond_graph, partition
from airo_qs.data.structures import PROTOTYPES, REPS, apply_variant, build_pristine
from airo_qs.simulation.model import build_fragment_model

def material_fragments(cfg, base_idx, system, proto):
    # generator; yields (mat_id, frags, bonds, syms) per variant, using the reference body above up to the partition call
    seed, d = cfg["seed"], cfg["data"]
    species = tuple(system.split("-"))
    rng = np.random.default_rng([seed, base_idx])
    reps = REPS[proto][int(rng.integers(len(REPS[proto])))]
    x_B = float(rng.uniform(*d["composition_range"]))
    swap = float(rng.uniform(0.0, d["swap_max"])) if PROTOTYPES[proto][2] else 0.0
    pristine, _ = build_pristine(proto, species, x_B, reps, rng, swap)
    size_probs = {int(k): v for k, v in d["fragment_sizes"].items()}
    for v in range(d["variants_per_base"]):
        rv = np.random.default_rng([seed, base_idx, 1000 + v])
        atoms, kept, vinfo = apply_variant(pristine, rv, cfg)
        bonds = bond_graph(atoms, cfg["model"]["bond_cutoff_factor"])
        syms = atoms.get_chemical_symbols()
        dist = {(a, b): r for a, b, r in bonds}
        frags, _ = partition(atoms, bonds, rv, size_probs, d["min_fragment_size"])
        yield f"b{base_idx:04d}v{v}", frags, bonds, syms

def members_model(members, syms, bonds, mcfg):
    # FragmentModel of the atoms in members (in that order): loc / pair exactly as the reference loop body, from dist = {(a, b): r for a, b, r in bonds}
    dist = {(a, b): r for a, b, r in bonds}
    loc = {m: k for k, m in enumerate(members)}
    pair = {(loc[a], loc[b]): r for (a, b), r in dist.items() if a in loc and b in loc}
    pair = {(min(a, b), max(a, b)): r for (a, b), r in pair.items()}
    return build_fragment_model([syms[m] for m in members], pair, mcfg)

def adjacent_pairs(frags, bonds) -> list:
    # owner = {atom: fi for fi, members in enumerate(frags) for atom in members}
    # pairs (min(fa, fb), max(fa, fb)) for every bond (a, b, r) with a and b both in owner and owner[a] != owner[b]
    # return sorted(set(pairs))
    owner = {atom: fi for fi, members in enumerate(frags) for atom in members}
    pairs = set()
    for a, b, r in bonds:
        if a in owner and b in owner and owner[a] != owner[b]:
            pairs.add((min(owner[a], owner[b]), max(owner[a], owner[b])))
    return sorted(pairs)

def fragment_pairs(cfg, base_idx, system, proto, max_sites=10):
    # for mat_id, frags, bonds, syms in material_fragments(...):
    #     for fi, fj in adjacent_pairs(frags, bonds):
    #         members = list(frags[fi]) + list(frags[fj]); skip if len(members) > max_sites
    #         yield mat_id, fi, fj, members_model(members, syms, bonds, cfg["model"])
    for mat_id, frags, bonds, syms in material_fragments(cfg, base_idx, system, proto):
        for fi, fj in adjacent_pairs(frags, bonds):
            members = list(frags[fi]) + list(frags[fj])
            if len(members) > max_sites:
                continue
            yield mat_id, fi, fj, members_model(members, syms, bonds, cfg["model"])