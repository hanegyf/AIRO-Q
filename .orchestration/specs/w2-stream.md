<objective>Create src/airoq/feedback/stream.py: the streaming runtime-feedback harness (online threshold multiplier).</objective>
<context>
Regions (rows) belong to materials. Materials arrive one at a time. A router decides all regions of the current material using a threshold multiplier `lam`; then the true energy `e_c` of the regions it ROUTED is revealed and `lam` is updated. Energies of unrouted regions must never be read (they may be NaN).
</context>
<files>src/airoq/feedback/stream.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
import numpy as np

def material_groups(mat_ids) -> list:
    # list of int index arrays, one per distinct material, materials in order of first appearance, indices ascending
    # example: ["b","a","b","c","a"] -> [array([0, 2]), array([1, 4]), array([3])]

def stream_order(n_materials: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).permutation(n_materials)

def route_stream(decide, g, e_c, n_sites, groups, order, eps, eta, m0) -> np.ndarray:
    # decide(idx, lam) -> bool array, the routing of rows idx at multiplier lam (callable supplied by the caller)
    # g: predicted energy per region (N,); e_c: true energy (N,); n_sites: atoms per region (N,)
    # groups: output of material_groups; order: sequence of positions into groups
    # returns z, bool array (N,)
    lam, rt, rp, up, atoms = 1.0, 0.0, 0.0, 0.0, 0.0
    z = np.zeros(len(g), dtype=bool)
    for m in order:
        idx = groups[m]
        zi = np.asarray(decide(idx, lam), dtype=bool)
        z[idx] = zi
        rt += e_c[idx[zi]].sum()        # true energy of routed regions (the only labels read)
        rp += g[idx[zi]].sum()          # predicted energy of routed regions
        up += g[idx[~zi]].sum()         # predicted energy left unrouted
        atoms += n_sites[idx].sum()
        kappa = (rt + m0) / (rp + m0)   # calibration of predictions from the revealed labels
        lam = lam * np.exp(-eta * (kappa * up / atoms / eps - 1.0))
        lam = min(max(lam, 1e-3), 1e3)
    return z
```
Implement exactly this algorithm (the body above is the reference; keep the comments short). Convert g, e_c, n_sites with np.asarray(..., dtype=float) first. Index e_c only with idx[zi].
</interface>
<tests>tests/test_stream.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_stream.py -q</tests>
<constraints>numpy only. Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 50 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
