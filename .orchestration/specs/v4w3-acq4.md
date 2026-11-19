<objective>Create src/airoq/t4/acq4.py: the T4 signals (k6, ub7, frozen SDP time), the tier read table for every router, and the CA-ACQ4 tier-acquisition comparator.</objective>
<context>
Functions you call (exist; do not reimplement):
```python
from airoq.t4.charges import READS, TIERS   # READS: dict name -> list of tiers; TIERS = ["uhf", "mp2", "krylov", "sdp", "qpe"]
from airoq.v4.ml4 import fit_predict_plus4
# fit_predict_plus4(train, val, test, seed, n_jobs=1, feats4=None) -> {"val": ndarray, "test": ndarray, "plus_feats": list}
from airoq.v4.mlk import cost_at_error
# cost_at_error(score, e_c, n_sites, cost, target) -> float: validation cost fraction of the score router at matched error target
```
Data frames have columns n_sites, E_uhf, e_k, e_sdp, E_c, quantum_cost.
</context>
<files>src/airoq/t4/acq4.py (new). Nothing else.</files>
<interface>
```python
import numpy as np

from airoq.t4.charges import READS, TIERS
from airoq.v4.ml4 import fit_predict_plus4
from airoq.v4.mlk import cost_at_error

T_SDP = {3: 1.504, 4: 0.675, 5: 7.108, 6: 42.021}  # frozen median SDP wall seconds by n (D42)
UHF_FREE = ("CU1", "CU2", "CU3", "CA1", "CA3", "CAS", "Oracle")  # routers that read no tier
FREE4 = ["kf_c", "rmax_c", "kf_j", "rmax_j"]  # Hamiltonian-only features, no tier needed
TIER_FEATS = {"krylov": ["k_gain", "k_sigma2"], "sdp": ["ub7"], "qpe": ["p0", "gap_clip"]}
TIERS_ACQ = ["krylov", "sdp", "qpe"]

def t4_signals(df):
    # n = df["n_sites"].to_numpy(float); return df.assign(k6=(df["E_uhf"] - df["e_k"]) / (0.07 * n),
    #     ub7=(df["E_uhf"] - df["e_sdp"] + 1e-4 * n) / (0.07 * n), sdp_time=df["n_sites"].map(T_SDP).astype(float))
    ...

def reads_of(name) -> list:
    # base = name[:-2] if name.endswith("-F") else name
    # list(READS[base]) if base in READS; [] if base in UHF_FREE; otherwise ["uhf", "mp2"]
    ...

def acq_select(train, val, test, seed, charges_val, n_jobs=1, cache=None) -> tuple:
    ...
```
acq_select (the tier-level CA-ACQ4 rule, D41):
- cache = {} if cache is None; fit(tiers) returns cache[tuple(tiers)], computing it on first use as
  fit_predict_plus4(train, val, test, seed, n_jobs, feats4=FREE4 + [f for t in tiers for f in TIER_FEATS[t]]).
- cv = val["quantum_cost"].to_numpy(float); vc(tiers) = cost_at_error(fit(tiers)["val"] / cv, val["E_c"], val["n_sites"], val["quantum_cost"], 0.010).
- acquired = []; for t in TIERS_ACQ: gain = vc(acquired) - vc(acquired + [t]); charge = charges_val[t].sum() / cv.sum(); if gain > charge: acquired = acquired + [t].
- p = fit(acquired); return acquired, p["val"] / cv, p["test"] / test["quantum_cost"].to_numpy(float).
charges_val is a dict tier -> per-region charge array over val rows (same units as quantum_cost).
</interface>
<tests>tests/test_v4_acq4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_acq4.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Style: spaces around operators and after commas; no section-header comments.</constraints>
<paths>Create the file at the RELATIVE path src/airoq/t4/acq4.py inside your current directory. Never use a path that starts with /home: a file written to the main tree is invisible to the tests and fails the task. Create NO other file, not even a temporary script.</paths>
<stop_conditions>If an imported function does not behave as described, stop and explain; do not improvise.</stop_conditions>
