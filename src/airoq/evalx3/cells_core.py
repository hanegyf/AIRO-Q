import math

import numpy as np

REL_EPS = [0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]

def split2(dev):
    return dev[dev["split"] == "train"], dev[dev["split"] == "val"]

def rel_targets(test, rels):
    e0 = test["E_c"].sum() / test["n_sites"].sum()
    return [float(r * e0) for r in rels]

def cell(area, name, train, val, test, targets, **opt):
    c = {"area": area, "name": name, "train": train.reset_index(drop=True), "val": val.reset_index(drop=True), "test": test.reset_index(drop=True),
         "targets": list(targets), "offset": 0.0, "order": "random", "fb_scale": 1.0, "fb_noise": 0.0, "price": None, "eps_grid": None, "eps_rel": None, "frac_targets": []}
    c.update(opt)
    return c

def cells_s1(dev, test, v3):
    tr, va = split2(dev)
    return [cell("S1", "core", tr, va, test, v3["abs_targets"])]

def cells_s2(dev, test, v3, seed):
    tr, va = split2(dev)
    out = []
    for f in v3["label_fractions"]:
        def sub(frame):
            bases = np.unique(frame["base_id"])
            perm = np.random.default_rng(seed).permutation(bases)  # same seed so smaller fractions nest in larger ones
            k = max(2, math.ceil(f * len(bases)))
            return frame[frame["base_id"].isin(perm[:k])]
        out.append(cell("S2", f"frac{f}", sub(tr), sub(va), test, v3["abs2"]))
    return out

def cells_group_out(area, col, dev, test, v3):
    tr, va = split2(dev)
    tes = [(value, test[test[col] == value]) for value in sorted(test[col].unique())]
    return [cell(area, str(value), tr[tr[col] != value], va[va[col] != value], te, rel_targets(te, v3["rel_targets"]), eps_rel=REL_EPS) for value, te in tes]

def cells_s5(dev, test_large, v3):
    tr, va = split2(dev)
    te = test_large[test_large["n_sites"] >= 7]
    return [cell("S5", "size78", tr, va, te, rel_targets(te, v3["rel_targets"]), eps_rel=REL_EPS)]

def cells_s6(dev, test, v3):
    def keep(frame):
        return frame[(frame["T"] <= 600) & (frame["vac_frac"] <= 0.02)]
    tr, va = split2(dev)
    te = test[(test["T"] >= 1200) & (test["T"] <= 1500) & (test["vac_frac"] >= 0.04) & (test["vac_frac"] <= 0.06)]
    return [cell("S6", "hot", keep(tr), keep(va), te, rel_targets(te, v3["rel_targets"]), eps_rel=REL_EPS)]

def cells_s15(dev, test, v3):
    tr, va = split2(dev)
    systems = [s for s in ("Ni-Co", "Ti-V") if (test["system"] == s).any()]
    return [cell("S15", s, tr[tr["system"] == s], va[va["system"] == s], test[test["system"] == s], rel_targets(test[test["system"] == s], v3["rel_targets"]), eps_rel=REL_EPS) for s in systems]
