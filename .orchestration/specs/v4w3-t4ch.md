<objective>Create src/airoq/t4/charges.py: per-region read charges of the T4 tiers in circuit-execution units (the unit of quantum_cost), and the tiers each T4 router reads.</objective>
<context>
Existing functions to import (src/airoq/v4/cost4.py; they accept numpy arrays):
```python
from airoq.v4.cost4 import PRICE_PAIRS, cpu_dollars, krylov_core_s, mp2_core_s, qpe_executions, uhf_core_s
# PRICE_PAIRS[name] = (p_c dollars per core-hour, p_q dollars per circuit execution)
# uhf_core_s(uhf_flops); mp2_core_s(n, Na, Nb); krylov_core_s(n, Na, Nb); cpu_dollars(core_s, p_c); qpe_executions(lambda1, n) -> executions
```
Data frame columns: n_sites, sector_uhf (a string like "(3, 2)"), uhf_flops, lambda1, sdp_time (measured SDP seconds per region). A CPU charge in dollars is converted to executions by dividing by p_q.
</context>
<files>src/airoq/t4/charges.py (create). Nothing else. src/airoq/t4/__init__.py exists.</files>
<interface>
```python
import numpy as np

TIERS = ["uhf", "mp2", "krylov", "sdp", "qpe"]
READS = {"CAS": [], "CU1": [], "CA5H+": ["uhf", "mp2"], "CA6+": ["uhf", "mp2"], "CA5H+4": ["uhf", "mp2", "krylov", "qpe"],
         "CA6+4": ["uhf", "mp2", "krylov", "qpe"], "CA-ALL4": ["uhf", "mp2", "krylov", "sdp", "qpe"],
         "T4a": ["uhf", "mp2", "krylov"], "T4b": ["uhf", "mp2", "sdp"], "T4c": ["uhf", "mp2", "krylov", "sdp"]}

def sectors(df):
    # parse sector_uhf strings "(a, b)" into two int arrays Na, Nb: s.strip("()").split(",")

def tier_charges(df, price) -> dict:
    # p_c, p_q = PRICE_PAIRS[price]; n = df["n_sites"].to_numpy(float); Na, Nb = sectors(df)
    # return {"uhf": cpu_dollars(uhf_core_s(df["uhf_flops"].to_numpy(float)), p_c) / p_q,
    #         "mp2": cpu_dollars(mp2_core_s(n, Na, Nb), p_c) / p_q, "krylov": cpu_dollars(krylov_core_s(n, Na, Nb), p_c) / p_q,
    #         "sdp": cpu_dollars(df["sdp_time"].to_numpy(float), p_c) / p_q, "qpe": np.asarray(qpe_executions(df["lambda1"].to_numpy(float), n), float)}

def charge_matrix(tiers, charges, K) -> np.ndarray:
    # N = len(next(iter(charges.values()))); row = np.zeros(N); for t in tiers: row = row + charges[t]
    # return np.tile(row, (K, 1))
```
</interface>
<tests>tests/test_v4_t4_charges.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_t4_charges.py -q</tests>
<constraints>numpy plus the import named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 40 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/t4/charges.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<paths>Create the file at the RELATIVE path src/airoq/t4/charges.py inside your current directory. Never use a path that starts with /home: a file written to the main tree is invisible to the tests and fails the task.</paths>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
