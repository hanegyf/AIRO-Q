<objective>Create src/airoq/v4/ho_core.py: turn the output of the T4 runner (run_seed4 with return_z=True) into v3-format result dicts for T1 (4 points, no charges) and T4 (2 points per price pair, with tier charges).</objective>
<context>
Functions you call (exist; do not reimplement):
```python
from airoq.t4.acq4 import t4_signals          # t4_signals(df) -> df with k6, ub7, sdp_time columns
from airoq.v4.ml4 import add_v4               # add_v4(df) -> df with gap_clip, k_gain columns
from airoq.t4.charges import charge_matrix, tier_charges
# tier_charges(df, price) -> dict tier -> per-region charge ndarray (N,)
# charge_matrix(tiers, charges, K) -> ndarray (K, N): the summed charges of the listed tiers, the same row repeated K times
from airoq.v4.agg4 import to_result
# to_result(Z, extra, test, targets, area, seed, pairs=None, name="core") -> dict
#   Z: dict router -> bool (K, N); extra: dict router -> (K, N) charge array (a router missing from extra pays nothing)
```
run_seed4 output keys used here: "Z" (dict router -> bool (K, N) over the test rows), "Z_acq" (dict price -> bool (K, N) for router "CA-ACQ4"),
"prices" (list of price names), "reads" (dict price -> dict router -> list of tiers; it covers every router in Z and "CA-ACQ4").
</context>
<files>src/airoq/v4/ho_core.py (new). Nothing else.</files>
<interface>
```python
import numpy as np

from airoq.t4.acq4 import t4_signals
from airoq.t4.charges import charge_matrix, tier_charges
from airoq.v4.agg4 import to_result
from airoq.v4.ml4 import add_v4

A4 = [0.005, 0.010, 0.020, 0.030]
A2 = [0.010, 0.020]

def test_frame(dev):
    # the test rows in the order the runner uses: d = add_v4(t4_signals(dev)); return d[d["split"] == "test"].reset_index(drop=True)
    ...

def core_results(res4, test, seed) -> dict:
    ...
```
core_results:
- t1 = to_result(dict(res4["Z"]), {}, test, A4, "T1", seed)
- for each price p in res4["prices"]: Zp = dict(res4["Z"]); Zp["CA-ACQ4"] = res4["Z_acq"][p]; ch = tier_charges(test, p); K = Zp["CA-ACQ4"].shape[0];
  extra = {n: charge_matrix(res4["reads"][p][n], ch, K) for n in Zp}; t4[p] = to_result(Zp, extra, test, A2, "T4", seed, name=p)
- return {"T1": t1, "T4": t4}
</interface>
<tests>tests/test_v4_ho_core.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_ho_core.py -q
The test runs the T4 runner on a small data set and can take several minutes; run it once.</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Style: spaces around operators and after commas; no section-header comments.</constraints>
<paths>Create the file at the RELATIVE path src/airoq/v4/ho_core.py inside your current directory. Never use a path that starts with /home: a file written to the main tree is invisible to the tests and fails the task. Create NO other file: no notes, no CHANGES.md, no test_import.py, no scripts.</paths>
<stop_conditions>If an imported function does not behave as described, stop and explain; do not improvise.</stop_conditions>
