<objective>Create src/airoq/bits4/sdp_block.py: the same PQG 2-RDM lower bound as src/airoq/bits4/sdp_rdm.py, but with every PSD condition split into its spin (S_z) blocks, which gives the identical optimum much faster.</objective>
<context>
Existing functions to import (do not modify them):
```python
from airoq.bits4.sdp_maps import g_map, pair_list, q_map, trace_map
# pair_list(K) -> [(p, q) for p < q]; M = len. q_map(K) -> (Aq, Bq, cq): vec(Q) = Aq @ xD + Bq @ xg + cq, Q is M x M
# g_map(K) -> (Ag, Bg): vec(G) = Ag @ xD + Bg @ xg, G is (K*K) x (K*K), row (p, q) -> p * K + q
# trace_map(K) -> At: At @ xD = (N - 1) * xg.   xD = row-major vec of D (M x M), xg = row-major vec of g (K x K); scipy sparse matrices
```
This is the reference problem of sdp_rdm.py (same variables, maps, objective and equality constraints; only the PSD constraints change):
```python
    K = 2 * n; pairs = pair_list(K); M = len(pairs); pid = {pr: i for i, pr in enumerate(pairs)}
    D = cp.Variable((M, M), symmetric=True); g = cp.Variable((K, K), symmetric=True); hP = cp.Parameter((K, K)); uP = cp.Parameter(n)
    xD = cp.vec(D, order="C"); xg = cp.vec(g, order="C")
    Aq, Bq, cq = q_map(K); Q = cp.reshape(Aq @ xD + Bq @ xg + cq, (M, M), order="C")
    Ag, Bg = g_map(K); G = cp.reshape(Ag @ xD + Bg @ xg, (K * K, K * K), order="C"); At = trace_map(K)
    cons = [D >> 0, (Q + Q.T) / 2 >> 0, (G + G.T) / 2 >> 0, g >> 0, np.eye(K) - g >> 0, cp.trace(g) == N, At @ xD == (N - 1) * xg]
    ku = [pid[(i, n + i)] for i in range(n)]
    energy = cp.sum(cp.multiply(hP, g)) + uP @ cp.hstack([D[k, k] for k in ku])
    # solve: hP.value = np.kron(np.eye(2), h); uP.value = U; prob.solve(solver="CLARABEL", static_regularization_constant=1e-6, reduced_tol_gap_abs=1e-6, reduced_tol_gap_rel=1e-6, reduced_tol_feas=1e-6)
```
Spin orbitals: p < n is spin up (spin_of = +1), p >= n is spin down (-1). Why blocks are exact: H conserves S_z, so an optimum exists whose D, Q, g are block-diagonal by total pair spin and whose G is block-diagonal by spin difference.
</context>
<files>src/airoq/bits4/sdp_block.py (create). Nothing else.</files>
<interface>
```python
import time
from functools import lru_cache
import cvxpy as cp
import numpy as np
from airoq.bits4.sdp_maps import g_map, pair_list, q_map, trace_map

def spin_of(p, n) -> int:            # 1 if p < n else -1

def pair_blocks(n) -> dict:
    # {s: [indices I of pair_list(2 * n) whose pair (p, q) has spin_of(p, n) + spin_of(q, n) == s]} for s in (2, 0, -2)

def unit_blocks(n) -> dict:
    # rows of G: index p * K + q (K = 2 n) for all p, q in range(K); {s: [those indices with spin_of(p, n) - spin_of(q, n) == s]} for s in (2, 0, -2)

@lru_cache(maxsize=1)
def _problem_block(n, N):
    # build exactly the reference problem above, but replace the constraints D >> 0, (Q + Q.T) / 2 >> 0, (G + G.T) / 2 >> 0, g >> 0, np.eye(K) - g >> 0 by:
    #   for each idx in pair_blocks(n).values(): D[np.ix_(idx, idx)] >> 0 and Qs[np.ix_(idx, idx)] >> 0, with Qs = (Q + Q.T) / 2
    #   for each idx in unit_blocks(n).values(): Gs[np.ix_(idx, idx)] >> 0, with Gs = (G + G.T) / 2
    #   for spin block u = list(range(n)) and d = list(range(n, 2 * n)): g[np.ix_(u, u)] >> 0, g[np.ix_(d, d)] >> 0, np.eye(n) - g[np.ix_(u, u)] >> 0, np.eye(n) - g[np.ix_(d, d)] >> 0
    #   and the off-block entries are zero: for every pair of different blocks a, b of pair_blocks: D[np.ix_(a, b)] == 0; and g[np.ix_(u, d)] == 0
    # keep cp.trace(g) == N and At @ xD == (N - 1) * xg; return prob, hP, uP

def sdp_lower_bound_block(h, U, N_el, solver="CLARABEL") -> dict:
    # as sdp_rdm.sdp_lower_bound: h, U as float arrays; prob, hP, uP = _problem_block(len(U), int(N_el)); set hP.value, uP.value; time the solve with the Clarabel settings above
    # return {"e_lb": float(prob.value), "status": prob.status, "time": seconds}
```
cvxpy indexing with np.ix_ on a Variable or an expression works: X[np.ix_(rows, cols)]. Convert index lists with np.array(idx).
</interface>
<tests>tests/test_v4_sdp_block.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_sdp_block.py -q</tests>
<constraints>numpy, cvxpy plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 70 lines.</constraints>
<warning>Attempt 1 failed only because it left test_import.py. Use the Write and Edit tools ONLY on src/airoq/bits4/sdp_block.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
