<objective>Create src/airoq/evalx3/cells_mod.py: evaluation cells for the scenarios that change options or corrupt test features.</objective>
<context>
Available, do not reimplement:
`from airoq.evalx3.cells_core import cell, split2`
`split2(dev) -> (train_frame, val_frame)`
`cell(area, name, train, val, test, targets, **opt) -> dict`  # opt can set: order, fb_scale, fb_noise, price, eps_grid, eps_rel, frac_targets
v3 is a dict with lists "abs2", "tight_errors", "routed_fractions", "uhf_noise_sd", "fb_noise_sd", "fb_bias", "prices".
</context>
<files>src/airoq/evalx3/cells_mod.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airoq.evalx3.cells_core import cell, split2

UHF_COLS = ["spin_contamination", "uhf_gap", "m_mp2", "g_count", "g_spread", "t_ub"]
TIGHT_EPS = [0.0005, 0.001, 0.0015, 0.002, 0.003]
TOP_EPS = [0.8, 0.85, 0.9, 0.93, 0.95, 0.97, 0.98, 0.99]

def cells_s7(dev, test, v3) -> list:
    # tr, va = split2(dev); [cell("S7", "tight", tr, va, test, v3["tight_errors"], frac_targets=v3["routed_fractions"], eps_grid=TIGHT_EPS, eps_rel=TOP_EPS)]

def cells_s8(dev, test, v3, seed) -> list:
    # tr, va = split2(dev). First cell "missing": te = test.copy(); for col in UHF_COLS: te[col] = tr[col].median()
    # noise = np.random.default_rng(seed).normal(size=(len(test), len(UHF_COLS)))        drawn ONCE, reused for every sd
    # then one cell per sd in v3["uhf_noise_sd"], name f"noise{sd}": te = test.copy(); for j, col in enumerate(UHF_COLS): te[col] = test[col].to_numpy(float) + sd * tr[col].std() * noise[:, j]
    # all cells: cell("S8", name, tr, va, te, v3["abs2"])

def cells_s11(dev, test, v3) -> list:
    # one cell per order in ("asc", "desc", "switch"): cell("S11", order, tr, va, test, v3["abs2"], order=order)

def cells_s12(dev, test, v3) -> list:
    # for sd in v3["fb_noise_sd"]: cell("S12", f"noise{sd}", tr, va, test, v3["abs2"], fb_noise=sd)
    # then for b in v3["fb_bias"]: cell("S12", f"bias{b}", tr, va, test, v3["abs2"], fb_scale=b)

def cells_x(dev, test, v3) -> list:
    # for p in v3["prices"]: cell("X", f"price{p}", tr, va, test, v3["abs2"], price=p)
```
</interface>
<tests>tests/test_v3_cells_mod.py (exists, do not edit; about a minute). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_cells_mod.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 45 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
