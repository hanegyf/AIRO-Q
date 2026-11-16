import numpy as np
from airoq.evalx3.cells_core import cell, split2

UHF_COLS = ["spin_contamination", "uhf_gap", "m_mp2", "g_count", "g_spread", "t_ub"]
TIGHT_EPS = [0.0005, 0.001, 0.0015, 0.002, 0.003]
TOP_EPS = [0.8, 0.85, 0.9, 0.93, 0.95, 0.97, 0.98, 0.99]

def cells_s7(dev, test, v3) -> list:
    tr, va = split2(dev)
    return [cell("S7", "tight", tr, va, test, v3["tight_errors"], frac_targets=v3["routed_fractions"], eps_grid=TIGHT_EPS, eps_rel=TOP_EPS)]

def cells_s8(dev, test, v3, seed) -> list:
    tr, va = split2(dev)
    cells = []

    # missing features cell
    te = test.copy()
    for col in UHF_COLS:
        te[col] = tr[col].median()
    cells.append(cell("S8", "missing", tr, va, te, v3["abs2"]))

    # noise cells
    noise = np.random.default_rng(seed).normal(size=(len(test), len(UHF_COLS)))
    for sd in v3["uhf_noise_sd"]:
        te = test.copy()
        for j, col in enumerate(UHF_COLS):
            te[col] = test[col].to_numpy(float) + sd * tr[col].std() * noise[:, j]
        cells.append(cell("S8", f"noise{sd}", tr, va, te, v3["abs2"]))

    return cells

def cells_s11(dev, test, v3) -> list:
    tr, va = split2(dev)
    cells = []
    for order in ("asc", "desc", "switch"):
        cells.append(cell("S11", order, tr, va, test, v3["abs2"], order=order))
    return cells

def cells_s12(dev, test, v3) -> list:
    tr, va = split2(dev)
    cells = []
    for sd in v3["fb_noise_sd"]:
        cells.append(cell("S12", f"noise{sd}", tr, va, test, v3["abs2"], fb_noise=sd))
    for b in v3["fb_bias"]:
        cells.append(cell("S12", f"bias{b}", tr, va, test, v3["abs2"], fb_scale=b))
    return cells

def cells_x(dev, test, v3) -> list:
    tr, va = split2(dev)
    cells = []
    for p in v3["prices"]:
        cells.append(cell("X", f"price{p}", tr, va, test, v3["abs2"], price=p))
    return cells
