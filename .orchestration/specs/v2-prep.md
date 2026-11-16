<objective>Create src/airoq/evalx3/prep.py: per-split signals for the v3 routers and the v3 preparation step, built on the existing v2 preparation.</objective>
<context>
Available, do not reimplement:
`from airoq.evalx.build import prepare`
`prepare(train, val, test, cfg, seed, n_jobs=1) -> {"val": P, "test": P}`  # P is a dict with "scores" (dict name -> array), "g" (dict name -> array), "cost" (array) and more
`from airoq.evalx3.plus import fit_plus, fit_reg, predict_plus, predict_reg`
`fit_plus(train, kind, seed, n_jobs=1) -> models`;  `predict_plus(models, df) -> {"base": array, "plus": array, "rmax": array, "smat": array}`
`fit_reg(df, feats, kind, seed, n_jobs=1) -> model`;  `predict_reg(model, df, feats) -> array`
`from airoq.bits.conformal import fit_bounds`     `fit_bounds(pred_val, y_val, alpha) -> {"q_lo": float, ...}`
`from airo_qs.evaluation.protocol import FEATS_STRUCT`   # list of structure feature column names
DataFrame columns used: quantum_cost, n_sites, spin_contamination, corr_index, m_mp2, g_spread, t_ub, E_c.
</context>
<files>src/airoq/evalx3/prep.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from airo_qs.evaluation.protocol import FEATS_STRUCT
from airoq.bits.conformal import fit_bounds
from airoq.evalx.build import prepare
from airoq.evalx3.plus import fit_plus, fit_reg, predict_plus, predict_reg

SIGNALS = ("r", "rp", "q", "u", "i", "m", "g", "c", "tn", "k", "rmax", "smat", "rs", "r3", "r4", "r5", "r6", "rp3", "rp4", "rp5", "rp6")

def signals(part, ph, pr, ps, q_lo) -> dict:
    # dict with the keys of SIGNALS in that order, float arrays (len(part),). c = quantum_cost, n = n_sites (as float arrays):
    # r = ph["base"] / c;  rp = ph["plus"] / c;  q = pr["base"] / c;  u = abs(ph["base"] - pr["base"]) / c
    # i = spin_contamination * n / c;  m = m_mp2 / c;  g = g_spread / c;  c (the key "c") = corr_index * n / c;  tn = t_ub / c
    # k = (ph["base"] - q_lo) / c;  rmax = ph["rmax"];  smat = ph["smat"];  rs = ps / c
    # r3, r4, r5 = np.where(n == size, r, -np.inf) for size 3, 4, 5;  r6 = np.where(n >= 6, r, -np.inf);  rp3 ... rp6 the same from rp

def prepare3(train, val, test, cfg, seed, n_jobs=1) -> dict:
    # base = prepare(train, val, test, cfg, seed, n_jobs)
    # mh = fit_plus(train, "hgb", seed, n_jobs); mr = fit_plus(train, "rf", seed, n_jobs)
    # sfeats = FEATS_STRUCT + ["quantum_cost"]; ms = fit_reg(train, sfeats, "hgb", seed, n_jobs)
    # q_lo = fit_bounds(predict_plus(mh, val)["base"], val["E_c"].to_numpy(dtype=float), cfg["v3"]["conformal_alpha"])["q_lo"]
    # for key, part in (("val", val), ("test", test)):
    #     ph = predict_plus(mh, part); pr = predict_plus(mr, part); ps = predict_reg(ms, part, sfeats)
    #     P = base[key]; s = signals(part, ph, pr, ps, q_lo); cost = part["quantum_cost"].to_numpy(dtype=float)
    #     P["sig"] = s
    #     P["scores"].update({"CA5H+": s["rp"], "CA5R+": pr["plus"] / cost, "CAS": s["rs"], "CA-CONF": s["k"]})
    #     P["g"].update({"CA5H+": ph["plus"], "CA5R+": pr["plus"], "CAS": ps, "CA-CONF": ph["base"]})
    # return base
```
</interface>
<tests>tests/test_v3_prep.py (exists, do not edit; it takes one to two minutes). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_prep.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 50 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
