<objective>Create src/airoq/experiments/gates4b.py: the certificate, probe-cost, tier and coupling-share viability statistics of v4.</objective>
<context>
Existing functions to import:
```python
from airoq.v4.cost4 import PRICE_PAIRS, cpu_dollars, krylov_core_s, mp2_core_s, probe_cost_ratio, qpe_executions, uhf_core_s
# PRICE_PAIRS[name] = (p_c dollars per core-hour, p_q dollars per execution); uhf_core_s(flops); mp2_core_s(n, Na, Nb); krylov_core_s(n, Na, Nb)
# cpu_dollars(core_s, p_c); qpe_executions(lambda1, n) (arrays allowed); probe_cost_ratio(probe_dollars, quantum_cost, p_q)
```
Columns: n_sites, critical (0/1), E_uhf, e_k, e_sdp (NaN where not computed), sdp_time (NaN likewise), uhf_flops, sector_uhf (a string like "(3, 2)"), lambda1, quantum_cost, E_c, mat_id, frag_id. A pairs table has mat_id, fi, fj, E_c_pair.
</context>
<files>src/airoq/experiments/gates4b.py (create). Nothing else.</files>
<interface>
```python
def krylov_cert(df) -> dict:
    # n = df["n_sites"]; fires = (df["E_uhf"] - df["e_k"]) >= 0.07 * n; crit = df["critical"] == 1
    # return {"fires": int(fires.sum()), "coverage": float((fires & crit).sum() / crit.sum()), "violations": int((fires & ~crit).sum()), "n_critical": int(crit.sum())}

def sdp_cert(df, margin=1e-4) -> dict:
    # d = df[df["e_sdp"].notna()]; n = d["n_sites"]; fires = (d["E_uhf"] - (d["e_sdp"] - margin * n)) <= 0.07 * n
    # non = d["critical"] == 0
    # return {"n_rows": int(len(d)), "fires": int(fires.sum()), "coverage": float((fires & non).sum() / max(int(non.sum()), 1)), "violations": int((fires & ~non).sum())}

def sectors(df):
    # Na, Nb int arrays parsed from sector_uhf strings: s.strip("()").split(",")

def probe_ratios(df, price="P_mid") -> dict:
    # p_c, p_q = PRICE_PAIRS[price]; n = n_sites array; Na, Nb = sectors(df); full = quantum_cost array
    # uhf = cpu_dollars(uhf_core_s(uhf_flops), p_c)
    # cost = {"uhf": uhf, "mp2": uhf + cpu_dollars(mp2_core_s(n, Na, Nb), p_c), "krylov": uhf + cpu_dollars(krylov_core_s(n, Na, Nb), p_c),
    #         "sdp": uhf + cpu_dollars(sdp_time, p_c), "qpe": uhf + qpe_executions(lambda1, n) * p_q}
    # return {k: float(np.nanmedian(probe_cost_ratio(v, full, p_q))) for k, v in cost.items()}

def tier_gate(ratios) -> dict:
    # order = [k for k in ["uhf", "mp2", "krylov", "sdp", "qpe"] if k in ratios]
    # ok = any(ratios[b] >= 3 * ratios[a] for a, b in zip(order, order[1:]))
    # return {"order": order, "pass": bool(ok)}

def coupling_share(regions, pairs) -> dict:
    # ec = regions.set_index(["mat_id", "frag_id"])["E_c"]
    # ei = ec.loc[list(zip(pairs["mat_id"], pairs["fi"]))].to_numpy(); ej likewise with fj
    # delta = pairs["E_c_pair"].to_numpy() - ei - ej; kappa = np.clip(delta, 0, None)
    # return {"share": float(kappa.sum() / (ec.sum() + kappa.sum())), "neg_mass": float(np.clip(delta, None, 0).sum()),
    #         "n_pairs": int(len(pairs)), "kappa_sum": float(kappa.sum()), "ec_sum": float(ec.sum())}
```
Use numpy arrays (.to_numpy(float)) for all arithmetic in probe_ratios.
</interface>
<tests>tests/test_v4_gates4b.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_gates4b.py -q</tests>
<constraints>No new dependencies (numpy, scipy, pandas, joblib, cvxpy and the project modules named above are installed). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/experiments/gates4b.py; never write test_import.py, test_*.py or any helper. Attempt 1 failed for that reason alone. Creating or leaving any file other than src/airoq/experiments/gates4b.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
