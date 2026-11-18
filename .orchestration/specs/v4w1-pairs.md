<objective>Create src/airoq/t5/pairs.py: regenerate the fragments of each material variant exactly as the dataset builder does, find bonded fragment pairs, and build the Hubbard model of each pair (both fragments plus the bonds across the cut).</objective>
<context>
Existing code to import (do not copy the library functions themselves):
```python
from airo_qs.data.dataset import fragment_models          # reference; the test compares with it
from airo_qs.data.fragments import bond_graph, partition   # bond_graph(atoms, factor) -> list of (a, b, r) with a < b; partition(atoms, bonds, rng, size_probs, min_size) -> (frags, info): frags = list of lists of atom indices
from airo_qs.data.structures import PROTOTYPES, REPS, apply_variant, build_pristine
from airo_qs.simulation.model import build_fragment_model  # build_fragment_model(symbols, pair_dist, mcfg) -> FragmentModel (fields symbols, h, U, N_el, bonds; property n)
```
This is the reference fragment_models body. material_fragments must reproduce it step by step (same random calls in the same order):
```python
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
        for fi, members in enumerate(frags):
            loc = {m: k for k, m in enumerate(members)}
            pair = {(loc[a], loc[b]): r for (a, b), r in dist.items() if a in loc and b in loc}
            pair = {(min(a, b), max(a, b)): r for (a, b), r in pair.items()}
            yield f"b{base_idx:04d}v{v}", fi, build_fragment_model([syms[m] for m in members], pair, cfg["model"])
```
</context>
<files>src/airoq/t5/pairs.py (create). Nothing else. src/airoq/t5/__init__.py exists.</files>
<interface>
```python
def material_fragments(cfg, base_idx, system, proto):
    # generator; yields (mat_id, frags, bonds, syms) per variant, using the reference body above up to the partition call

def members_model(members, syms, bonds, mcfg):
    # FragmentModel of the atoms in members (in that order): loc / pair exactly as the reference loop body, from dist = {(a, b): r for a, b, r in bonds}

def adjacent_pairs(frags, bonds) -> list:
    # owner = {atom: fi for fi, members in enumerate(frags) for atom in members}
    # pairs (min(fa, fb), max(fa, fb)) for every bond (a, b, r) with a and b both in owner and owner[a] != owner[b]
    # return sorted(set(pairs))

def fragment_pairs(cfg, base_idx, system, proto, max_sites=10):
    # for mat_id, frags, bonds, syms in material_fragments(...):
    #     for fi, fj in adjacent_pairs(frags, bonds):
    #         members = list(frags[fi]) + list(frags[fj]); skip if len(members) > max_sites
    #         yield mat_id, fi, fj, members_model(members, syms, bonds, cfg["model"])
```
</interface>
<attempt_1_failure>
Attempt 1 failed: "ValueError: not enough values to unpack (expected 4, got 3)" in fragment_pairs, because material_fragments yielded 3 values. material_fragments must end each variant iteration with exactly
    yield f"b{base_idx:04d}v{v}", frags, bonds, syms
(four values: the mat_id string, the list of fragments, the bond list returned by bond_graph, the list of chemical symbols), right after the partition call, with no inner loop over fragments.
</attempt_1_failure>
<tests>tests/test_v4_pairs.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_pairs.py -q</tests>
<constraints>numpy and scipy only (plus the imports named above). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Creating or leaving any file other than src/airoq/t5/pairs.py fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
