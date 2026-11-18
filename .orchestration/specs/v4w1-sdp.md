<objective>Create src/airoq/bits4/sdp_rdm.py: a PQG 2-RDM semidefinite lower bound on the ground energy of a Hubbard region, with the cvxpy problem built once per (n, N) and reused through parameters.</objective>
<context>
Existing module (import it): `from airoq.bits4.sdp_maps import pair_list, q_map, g_map, trace_map`
- pair_list(K) -> list of (p, q), p < q, M = len. q_map(K) -> (Aq, Bq, cq) with vec(Q) = Aq @ xD + Bq @ xg + cq (Q is M x M). g_map(K) -> (Ag, Bg) with vec(G) = Ag @ xD + Bg @ xg (G is K*K x K*K). trace_map(K) -> At with At @ xD = (N - 1) * xg. xD = row-major vec of the M x M matrix D, xg = row-major vec of the K x K matrix g. All maps are scipy csr matrices.
Spin orbitals: K = 2 n; orbital i = site i spin up, orbital n + i = site i spin down. The energy is E = sum(kron(eye(2), h) * g) + sum_i U[i] * D[k_i, k_i] with k_i = index of the pair (i, n + i) in pair_list(K).
</context>
<files>src/airoq/bits4/sdp_rdm.py (create). Nothing else.</files>
<interface>
```python
import time
from functools import lru_cache
import cvxpy as cp
import numpy as np

@lru_cache(maxsize=None)
def _problem(n, N):
    # K = 2 * n; pairs = pair_list(K); M = len(pairs); pid = {pr: i for i, pr in enumerate(pairs)}
    # D = cp.Variable((M, M), symmetric=True); g = cp.Variable((K, K), symmetric=True)
    # hP = cp.Parameter((K, K)); uP = cp.Parameter(n)
    # xD = cp.vec(D, order="C"); xg = cp.vec(g, order="C")
    # Aq, Bq, cq = q_map(K); Q = cp.reshape(Aq @ xD + Bq @ xg + cq, (M, M), order="C")
    # Ag, Bg = g_map(K); G = cp.reshape(Ag @ xD + Bg @ xg, (K * K, K * K), order="C")
    # At = trace_map(K)
    # cons = [D >> 0, (Q + Q.T) / 2 >> 0, (G + G.T) / 2 >> 0, g >> 0, np.eye(K) - g >> 0, cp.trace(g) == N, At @ xD == (N - 1) * xg]
    # ku = [pid[(i, n + i)] for i in range(n)]
    # energy = cp.sum(cp.multiply(hP, g)) + uP @ cp.hstack([D[k, k] for k in ku])
    # return cp.Problem(cp.Minimize(energy), cons), hP, uP

def sdp_lower_bound(h, U, N_el, solver="CLARABEL") -> dict:
    # h, U = np.asarray(h, float), np.asarray(U, float); n = len(U)
    # prob, hP, uP = _problem(n, int(N_el)); hP.value = np.kron(np.eye(2), h); uP.value = U
    # t0 = time.perf_counter(); prob.solve(solver=solver)
    # return {"e_lb": float(prob.value), "status": prob.status, "time": time.perf_counter() - t0}
```
</interface>
<attempt_1_failure>
Attempt 1 failed with "NameError: name 'pair_list' is not defined" (sdp_rdm.py line 9): the import was missing. The file must start with exactly these imports:
import time
from functools import lru_cache
import cvxpy as cp
import numpy as np
from airoq.bits4.sdp_maps import g_map, pair_list, q_map, trace_map
</attempt_1_failure>
<tests>tests/test_v4_sdp_rdm.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_sdp_rdm.py -q</tests>
<constraints>No new dependencies (numpy, scipy, pandas, joblib, cvxpy and the project modules named above are installed). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/bits4/sdp_rdm.py; never write test_import.py, test_*.py or any helper. Creating or leaving any file other than src/airoq/bits4/sdp_rdm.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
