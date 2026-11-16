<objective>Create src/airoq/evalx3/cells_hw.py: evaluation cells for the hardware scenarios (imperfect quantum solver, depth-based cost, hardware limits).</objective>
<context>
Available, do not reimplement:
`from airoq.evalx3.cells_core import REL_EPS, cell, split2`     `split2(dev) -> (train, val)`;  `cell(area, name, train, val, test, targets, **opt) -> dict` (opt: offset, eps_rel, ...)
`from airoq.hw.hw_model import attach_hw_columns`              `attach_hw_columns(df, fit, L) -> copy of df with extra columns "depth" and "n_cx"`
`from airoq.hw.noise_model import identity_coefficient_from_row, quantum_region_error`
`identity_coefficient_from_row(n_sites, chi_mean, U_mean, kappa) -> array`;  `quantum_region_error(E_ed, E_c, c_I, n_cx, p2q, recovered) -> array` (recovered may be an array)
Frame columns used: E_c, E_ed, n_sites, chi_mean, U_mean, v_gain3, q, shots_per_eval, quantum_cost. v3 has lists "p2q", "s9_targets", "abs_targets", "q_max", "depth_quantiles", "s14_fracs".
</context>
<files>src/airoq/evalx3/cells_hw.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airoq.evalx3.cells_core import REL_EPS, cell, split2
from airoq.hw.hw_model import attach_hw_columns
from airoq.hw.noise_model import identity_coefficient_from_row, quantum_region_error

def with_gain(frame, p, hw_fit, kappa) -> tuple:
    # returns (frame copy whose E_c is the error REMOVED by routing the region, residual array)
    # e = frame["E_c"].to_numpy(float); h = attach_hw_columns(frame, hw_fit, 3)
    # cI = identity_coefficient_from_row(frame["n_sites"], frame["chi_mean"], frame["U_mean"], kappa)
    # rec = np.clip(frame["v_gain3"].to_numpy(float) / np.maximum(e, 1e-12), 0.0, 1.0)
    # res = np.asarray(quantum_region_error(frame["E_ed"], e, cI, h["n_cx"], p, rec), float)
    # out = frame.copy(); out["E_c"] = e - res; return out, res

def cells_s9(dev, test, v3, hw_fit, kappa) -> list:
    # tr, va = split2(dev); atoms = test["n_sites"].sum(); e0 = test["E_c"].sum() / atoms
    # for p in v3["p2q"]: te, res = with_gain(test, p, hw_fit, kappa)
    #     cell("S9", f"p{p}", with_gain(tr, p, hw_fit, kappa)[0], with_gain(va, p, hw_fit, kappa)[0], te, [t * e0 for t in v3["s9_targets"]],
    #          offset=float(res.sum() / atoms), eps_rel=REL_EPS)

def cells_s13(dev, test, v3, hw_fit) -> list:
    # te = test.copy(); te["quantum_cost"] = test["shots_per_eval"].to_numpy(float) * attach_hw_columns(test, hw_fit, 3)["depth"].to_numpy(float)
    # [cell("S13", "depthcost", tr, va, te, v3["abs_targets"])]

def cells_s14(dev, test, v3, hw_fit) -> list:
    # tr, va = split2(dev); depth_tr = attach_hw_columns(tr, hw_fit, 3)["depth"]
    # limits = [(f"q{m}", lambda f, m=m: f["q"].to_numpy() <= m) for m in v3["q_max"]]
    # limits += [(f"d{x}", lambda f, lim=float(depth_tr.quantile(x)): attach_hw_columns(f, hw_fit, 3)["depth"].to_numpy() <= lim) for x in v3["depth_quantiles"]]
    # zero(f, ok): out = f.copy(); out["E_c"] = np.where(ok(f), f["E_c"], 0.0); return out
    # for name, ok in limits: atoms = test["n_sites"].sum(); e0 = test["E_c"].sum() / atoms; off = float(test["E_c"][~ok(test)].sum() / atoms)
    #     cell("S14", name, zero(tr, ok), zero(va, ok), zero(test, ok), [off + x * (e0 - off) for x in v3["s14_fracs"]], offset=off, eps_rel=REL_EPS)
```
</interface>
<tests>tests/test_v3_cells_hw.py (exists, do not edit; about a minute). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_cells_hw.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 50 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed three tests (one test assertion was too strict and has been corrected). Fix these points:
1. cells_s13 must change the cost of the TEST frame only: pass the train and validation frames from split2(dev) to cell() unchanged.
2. test_s9_cells raised `KeyError: 0`: never index a pandas Series or DataFrame with [0]; with_gain returns a tuple (frame, residual array), take its parts with tuple unpacking, and convert columns with .to_numpy(float) before arithmetic.
3. In cells_s14 the lambdas must capture their loop variable through a default argument exactly as written in the interface (m=m, lim=...).
Implement the interface comments literally. Create exactly one file inside the current directory; no scratch or test files.</retry_note>
