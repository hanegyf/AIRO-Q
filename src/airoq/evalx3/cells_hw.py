import numpy as np
from airoq.evalx3.cells_core import REL_EPS, cell, split2
from airoq.hw.hw_model import attach_hw_columns
from airoq.hw.noise_model import identity_coefficient_from_row, quantum_region_error

def with_gain(frame, p, hw_fit, kappa):
    # returns (frame copy whose E_c is the error REMOVED by routing the region, residual array)
    e = frame["E_c"].to_numpy(float)
    h = attach_hw_columns(frame, hw_fit, 3)
    cI = identity_coefficient_from_row(frame["n_sites"], frame["chi_mean"], frame["U_mean"], kappa)
    rec = np.clip(frame["v_gain3"].to_numpy(float) / np.maximum(e, 1e-12), 0.0, 1.0)
    res = np.asarray(quantum_region_error(frame["E_ed"], e, cI, h["n_cx"], p, rec), float)
    out = frame.copy()
    out["E_c"] = e - res
    return out, res

def cells_s9(dev, test, v3, hw_fit, kappa):
    tr, va = split2(dev)
    atoms = test["n_sites"].sum()
    e0 = test["E_c"].sum() / atoms
    cells = []
    for p in v3["p2q"]:
        te, res = with_gain(test, p, hw_fit, kappa)
        tr_gained, _ = with_gain(tr, p, hw_fit, kappa)
        va_gained, _ = with_gain(va, p, hw_fit, kappa)
        cells.append(cell("S9", f"p{p}", tr_gained, va_gained, te, [t * e0 for t in v3["s9_targets"]],
                          offset=float(res.sum() / atoms), eps_rel=REL_EPS))
    return cells

def cells_s13(dev, test, v3, hw_fit):
    tr, va = split2(dev)
    raw = test["shots_per_eval"].to_numpy(float) * attach_hw_columns(test, hw_fit, 3)["depth"].to_numpy(float)
    te = test.copy()
    te["quantum_cost"] = raw * (test["quantum_cost"].to_numpy(float).sum() / raw.sum())
    return [cell("S13", "depthnorm", tr, va, te, v3["abs_targets"])]

def cells_s14(dev, test, v3, hw_fit):
    tr, va = split2(dev)
    depth_tr = attach_hw_columns(tr, hw_fit, 3)["depth"]
    limits = [(f"q{m}", lambda f, m=m: f["q"].to_numpy() <= m) for m in v3["q_max"]]
    limits += [(f"d{x}", lambda f, lim=float(depth_tr.quantile(x)): attach_hw_columns(f, hw_fit, 3)["depth"].to_numpy() <= lim) for x in v3["depth_quantiles"]]
    zero = lambda f, ok: f.copy().assign(E_c=np.where(ok(f), f["E_c"], 0.0))
    cells = []
    for name, ok in limits:
        atoms = test["n_sites"].sum()
        e0 = test["E_c"].sum() / atoms
        off = float(test["E_c"][~ok(test)].sum() / atoms)
        cells.append(cell("S14", name, zero(tr, ok), zero(va, ok), zero(test, ok), [off + x * (e0 - off) for x in v3["s14_fracs"]], offset=off, eps_rel=REL_EPS))
    return cells
