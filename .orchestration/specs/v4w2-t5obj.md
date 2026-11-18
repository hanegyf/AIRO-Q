<objective>Create src/airoq/t5/objective.py: the pre-registered coupled-region error of test T5 (region error plus the boundary term kappa for every bonded pair with at least one unrouted end).</objective>
<context>
regions: a data frame of regions with columns mat_id, frag_id, E_c, n_sites, quantum_cost (row order = region index). pairs: a data frame with columns mat_id, fi, fj, E_c_pair, one row per bonded fragment pair (fi < fj are frag_id values in the same mat_id).
Definitions (ACCEPTANCE_V4 section 8): Delta_ij = E_c_pair - E_c(i) - E_c(j); kappa_ij = max(Delta_ij, 0).
Error of a routing z (bool per region): [sum over unrouted i of E_c(i) + sum over pairs with z_i False or z_j False of kappa_ij] / sum of n_sites. Cost fraction: sum over routed of quantum_cost / total quantum_cost.
</context>
<files>src/airoq/t5/objective.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def pair_index(regions, pairs):
    # pos = {(m, f): k for k, (m, f) in enumerate(zip(regions["mat_id"], regions["frag_id"]))}
    # ii = np.array([pos[(m, f)] for m, f in zip(pairs["mat_id"], pairs["fi"])], dtype=np.int64); jj likewise with fj
    # return ii, jj

def pair_kappa(regions, pairs) -> np.ndarray:
    # ii, jj = pair_index(regions, pairs); e = regions["E_c"].to_numpy(float)
    # return np.clip(pairs["E_c_pair"].to_numpy(float) - e[ii] - e[jj], 0.0, None)

def neighbours(n, ii, jj) -> list:
    # nb = [[] for _ in range(n)]; for a, b in zip(ii, jj): nb[a].append(int(b)); nb[b].append(int(a))
    # return [sorted(x) for x in nb]

def coupled_error(Z, e_c, n_sites, ii, jj, kappa) -> np.ndarray:
    # Z = np.atleast_2d(np.asarray(Z, bool)); open_pair = ~(Z[:, ii] & Z[:, jj])
    # return ((~Z).astype(float) @ np.asarray(e_c, float) + open_pair.astype(float) @ np.asarray(kappa, float)) / np.asarray(n_sites, float).sum()

def coupled_curve(Z, e_c, n_sites, cost, ii, jj, kappa):
    # Z = np.atleast_2d(np.asarray(Z, bool)); cost = np.asarray(cost, float)
    # return coupled_error(Z, e_c, n_sites, ii, jj, kappa), Z.astype(float) @ cost / cost.sum()
```
</interface>
<tests>tests/test_v4_t5_objective.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t5_objective.py -q</tests>
<constraints>numpy only (pandas for the data frames). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 50 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/t5/objective.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
