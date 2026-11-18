<objective>Create src/airoq/v4/ml4.py: the v4-informed ML comparator CA5H+4, i.e. the v3 CA5H+ regressor recipe with every v4 signal added as a feature.</objective>
<context>
Existing functions to import:
```python
from airo_qs.evaluation.protocol import FEATS_STRUCT                  # list of column names
from airoq.suite.direct import direct_features                       # direct_features() -> list of column names
from airoq.evalx3.plus import fit_plus, fit_reg, oof_predict, predict_plus, predict_reg
# fit_reg(df, feats, kind, seed, n_jobs=1) -> model; predict_reg(model, df, feats) -> array; oof_predict(df, feats, kind, seed) -> array
# fit_plus(train, kind, seed, n_jobs=1, extra=None) -> dict with keys "base", "plus", "feats", "plus_feats"; extra is a dict name -> array of len(train), added as features
# predict_plus(models, df, extra=None) -> dict with "plus" (E_c predictions); extra dict name -> array of len(df)
```
Data frames have the columns of the dataset plus the v4 columns kf_c, rmax_c, kf_j, rmax_j, p0, k_sigma2, gap_sec, e_k.
</context>
<files>src/airoq/v4/ml4.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

V4_FEATS = ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2"]

def add_v4(df):
    # return df.assign(gap_clip=np.maximum(df["gap_sec"], 0.07 * df["n_sites"]), k_gain=df["E_uhf"] - df["e_k"])

def v4_extra(part) -> dict:
    # return {f: part[f].to_numpy(float) for f in V4_FEATS}

def fit_predict_plus4(train, val, test, seed, n_jobs=1) -> dict:
    # feats = direct_features(); sfeats = FEATS_STRUCT + ["quantum_cost"]
    # oh = oof_predict(train, feats, "hgb", seed); orf = oof_predict(train, feats, "rf", seed); os_ = oof_predict(train, sfeats, "hgb", seed)
    # ex_tr = {"p_hgb": oh, "p_rf": orf, "p_abs": np.abs(oh - orf), "p_s": os_, **v4_extra(train)}
    # mh = fit_plus(train, "hgb", seed, n_jobs, ex_tr); mr = fit_plus(train, "rf", seed, n_jobs, ex_tr); ms = fit_reg(train, sfeats, "hgb", seed, n_jobs)
    # def extra(part): bh = predict_reg(mh["base"], part, feats); br = predict_reg(mr["base"], part, feats); ps = predict_reg(ms, part, sfeats)
    #     return {"p_hgb": bh, "p_rf": br, "p_abs": np.abs(bh - br), "p_s": ps, **v4_extra(part)}
    # return {"val": predict_plus(mh, val, extra(val))["plus"], "test": predict_plus(mh, test, extra(test))["plus"], "plus_feats": list(mh["plus_feats"])}
```
</interface>
<attempt_1_failure>
Attempt 1 failed only in test_add_v4: `assert V4_FEATS == ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2"]`. V4_FEATS must be exactly this list of 8 names in this order, nothing added or removed. Everything else passed.
</attempt_1_failure>
<tests>tests/test_v4_ml4.py (exists, do not edit; it imports tests/v4_small.py). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_ml4.py -q</tests>
<constraints>numpy only plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 40 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/v4/ml4.py; never write test_import.py, test_*.py or any helper. Creating or leaving any file other than src/airoq/v4/ml4.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
