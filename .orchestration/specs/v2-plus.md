<objective>Create src/airoq/evalx3/plus.py: direct regressors of region energy on an extended feature list (the "ML plus" comparators), with out-of-fold predictions and material-level aggregate features.</objective>
<context>
DataFrames have columns E_c (target), quantum_cost, n_sites, mat_id, base_id, the features of direct_features(), and the new columns t_ub, m_mp2, g_count, g_spread.
Available: `from airoq.suite.direct import direct_features`   `direct_features() -> list of column names`
The two model kinds must use exactly these settings:
  "hgb": HistGradientBoostingRegressor(max_iter=600, learning_rate=0.05, random_state=seed)
  "rf":  RandomForestRegressor(n_estimators=300, min_samples_leaf=3, max_features=0.5, n_jobs=n_jobs, random_state=seed)
</context>
<files>src/airoq/evalx3/plus.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from airoq.suite.direct import direct_features

NEWF = ["t_ub", "m_mp2", "g_count", "g_spread"]

def fit_reg(df, feats, kind, seed, n_jobs=1):
    # model of the given kind fitted on X = df[feats].to_numpy(dtype=np.float64), y = df["E_c"].to_numpy(dtype=np.float64); KeyError for another kind

def predict_reg(model, df, feats) -> np.ndarray:
    # np.clip(model.predict(df[feats].to_numpy(dtype=np.float64)), 1e-6, None)

def oof_predict(df, feats, kind, seed, n_folds=3) -> np.ndarray:
    # out-of-fold predictions (len(df),): bases = np.unique(df["base_id"]); np.random.default_rng(seed).shuffle(bases)
    # for each part of np.array_split(bases, n_folds): test = df["base_id"].isin(part).to_numpy()
    #     out[test] = predict_reg(fit_reg(df[~test], feats, kind, seed), df[test], feats)

def material_agg(df, pred) -> dict:
    # per-material aggregates broadcast back to the rows, as float arrays (len(df),):
    # "rmax": max over the rows of the same mat_id of pred / quantum_cost;  "smat": sum of pred / sum of n_sites over the rows of the same mat_id
    # use pandas groupby(df["mat_id"].to_numpy()).transform on Series built with index=df.index

def fit_plus(train, kind, seed, n_jobs=1) -> dict:
    # feats = direct_features(); plus_feats = feats + NEWF + ["rmax", "smat"]
    # base = fit_reg(train, feats, kind, seed, n_jobs); agg = material_agg(train, oof_predict(train, feats, kind, seed))
    # plus = fit_reg(train.assign(**agg), plus_feats, kind, seed, n_jobs)
    # return {"base": base, "plus": plus, "feats": feats, "plus_feats": plus_feats}

def predict_plus(models, df) -> dict:
    # base = predict_reg(models["base"], df, models["feats"]); agg = material_agg(df, base)
    # plus = predict_reg(models["plus"], df.assign(**agg), models["plus_feats"])
    # return {"base": base, "plus": plus, "rmax": agg["rmax"], "smat": agg["smat"]}
```
</interface>
<tests>tests/test_v3_plus.py (exists, do not edit; it takes about one minute). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_plus.py -q</tests>
<constraints>Only the imports above (pandas may be imported as pd). Do not edit tests or any other file. Write the file with a relative path inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 60 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
<retry_note>Attempt 1 failed only in material_agg: "smat" was wrong. Implement literally:
    mat = df["mat_id"].to_numpy(); pred = np.asarray(pred, float)
    ratio = pd.Series(pred / df["quantum_cost"].to_numpy(float)); p = pd.Series(pred); n = pd.Series(df["n_sites"].to_numpy(float))
    rmax = ratio.groupby(mat).transform("max").to_numpy()
    smat = (p.groupby(mat).transform("sum") / n.groupby(mat).transform("sum")).to_numpy()
    return {"rmax": rmax, "smat": smat}
(import pandas as pd). Everything else in the spec stays as written. Create exactly one file.</retry_note>
