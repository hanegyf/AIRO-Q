<objective>Create src/airoq/evalx/build.py: fit all models for one seed and return every router's score and energy prediction on the validation and test rows.</objective>
<context>
Existing functions to call (do not edit):
```python
from airo_qs.evaluation.protocol import fit_ml, make_split
# fit_ml(train_df, cfg, seed, n_jobs=1) -> (m_s, m_a)
# make_split(df_part, m_s, m_a) -> Split with .df (the DataFrame), .ml_s and .ml_a (DataFrames with float column "e_hat")
from airoq.suite.scores import SCORE_NAMES, score
# SCORE_NAMES = ("CU1","CU2","CU3","CA1","CA2","CA3","CA3A"); score(name, split) -> float64 array (N,)
from airoq.suite.direct import fit_direct, predict_energy, direct_score
# fit_direct(train_df, kind, seed, n_jobs=1) -> model, kind in ("hgb", "rf")
# predict_energy(model, df) -> float64 (N,);  direct_score(model, df) -> float64 (N,)
```
DataFrame columns used: `E_c`, `n_sites`, `quantum_cost`, `spin_contamination`, `mat_id`, `base_id`, `system`. The caller passes train, val, test already with reset_index(drop=True).
</context>
<files>src/airoq/evalx/build.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
ROUTER_SCORES = ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A", "CA5H", "CA5R", "Oracle")

def prepare(train, val, test, cfg, seed, n_jobs=1) -> dict:
    # m_s, m_a = fit_ml(train, cfg, seed, n_jobs=n_jobs)
    # hgb = fit_direct(train, "hgb", seed, n_jobs); rf = fit_direct(train, "rf", seed, n_jobs)
    # for key, part in (("val", val), ("test", test)):
    #     S = make_split(part, m_s, m_a)
    #     n = part["n_sites"] as float64 array; c = part["quantum_cost"] as float64; e_c = part["E_c"] as float64
    #     gs = S.ml_s["e_hat"] as float64 * n        (predicted region energy, structure model)
    #     ga = S.ml_a["e_hat"] as float64 * n        (predicted region energy, all-features model)
    #     scores = {name: score(name, S) for name in SCORE_NAMES}
    #     scores["CA5H"] = direct_score(hgb, part); scores["CA5R"] = direct_score(rf, part); scores["Oracle"] = e_c / c
    #     g = {"CU1": gs, "CA1": gs, "CA3": gs, "CU2": ga, "CU3": ga, "CA2": ga, "CA3A": ga,
    #          "CA5H": predict_energy(hgb, part), "CA5R": predict_energy(rf, part)}
    #     out[key] = {"scores": scores, "g": g, "i": spin_contamination * n / c, "e_c": e_c, "n_sites": n, "cost": c,
    #                 "err_w": e_c / n.sum(), "mat_id": part["mat_id"].to_numpy(), "base_id": part["base_id"].to_numpy(),
    #                 "system": part["system"].to_numpy()}
    # return out   (keys "val" and "test")
```
All numeric arrays must be numpy float64 of shape (len(part),).
</interface>
<tests>tests/test_build.py (exists, do not edit). Acceptance command (about 1 minute):
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_build.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 60 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
