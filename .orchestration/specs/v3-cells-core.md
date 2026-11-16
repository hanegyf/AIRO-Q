<objective>Create src/airoq/evalx3/cells_core.py: build the evaluation cells (train, validation and test frames plus targets) for the scenarios that only select rows.</objective>
<context>
dev is a DataFrame with a column "split" ("train", "val", "test"); test is a DataFrame of test rows. Columns used: split, base_id, system, prototype, T, vac_frac, n_sites, E_c. v3 is a dict with keys "abs_targets", "abs2", "rel_targets", "label_fractions" (lists of floats).
</context>
<files>src/airoq/evalx3/cells_core.py (create). Nothing else.</files>
<interface>
```python
import math
import numpy as np

REL_EPS = [0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]

def split2(dev):
    # (dev[dev["split"] == "train"], dev[dev["split"] == "val"])

def rel_targets(test, rels) -> list:
    # e0 = test["E_c"].sum() / test["n_sites"].sum(); return [float(r * e0) for r in rels]

def cell(area, name, train, val, test, targets, **opt) -> dict:
    # c = {"area": area, "name": name, "train": train.reset_index(drop=True), "val": val.reset_index(drop=True), "test": test.reset_index(drop=True),
    #      "targets": list(targets), "offset": 0.0, "order": "random", "fb_scale": 1.0, "fb_noise": 0.0, "price": None, "eps_grid": None, "eps_rel": None, "frac_targets": []}
    # c.update(opt); return c

def cells_s1(dev, test, v3) -> list:
    # tr, va = split2(dev); return [cell("S1", "core", tr, va, test, v3["abs_targets"])]

def cells_s2(dev, test, v3, seed) -> list:
    # label scarcity. tr, va = split2(dev). One cell per f in v3["label_fractions"], name f"frac{f}", targets v3["abs2"].
    # sub(frame): bases = np.unique(frame["base_id"]); perm = np.random.default_rng(seed).permutation(bases); k = max(2, math.ceil(f * len(bases)))
    #             return frame[frame["base_id"].isin(perm[:k])]
    # cell("S2", f"frac{f}", sub(tr), sub(va), test, v3["abs2"])

def cells_group_out(area, col, dev, test, v3) -> list:
    # leave one group out. tr, va = split2(dev). For value in sorted(test[col].unique()):
    #     te = test[test[col] == value]
    #     cell(area, str(value), tr[tr[col] != value], va[va[col] != value], te, rel_targets(te, v3["rel_targets"]), eps_rel=REL_EPS)

def cells_s5(dev, test_large, v3) -> list:
    # tr, va = split2(dev); te = test_large[test_large["n_sites"] >= 7]; [cell("S5", "size78", tr, va, te, rel_targets(te, v3["rel_targets"]), eps_rel=REL_EPS)]

def cells_s6(dev, test, v3) -> list:
    # keep(frame) = frame[(frame["T"] <= 600) & (frame["vac_frac"] <= 0.02)]; te = test[(test["T"] >= 1200) & (test["vac_frac"] >= 0.04)]
    # [cell("S6", "hot", keep(tr), keep(va), te, rel_targets(te, v3["rel_targets"]), eps_rel=REL_EPS)]

def cells_s15(dev, test, v3) -> list:
    # for s in ("Ni-Co", "Ti-V"), skipping s when test has no row of that system: tr, va, te restricted to system == s
    #     cell("S15", s, tr_s, va_s, te_s, rel_targets(te_s, v3["rel_targets"]), eps_rel=REL_EPS)
```
</interface>
<tests>tests/test_v3_cells_core.py (exists, do not edit; it takes about a minute). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_cells_core.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 70 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed one assertion that was too strict in the test (the small test dataset has no training rows for one system); the test has been corrected. Implement the spec as written. Create exactly one file.</retry_note>
