<objective>Create src/airoq/experiments/gates4a.py: fit the v3 ML* regressor (CA5H+) on development train rows, form the residual on validation rows, and compute the ΔI viability statistic for the v4 signals.</objective>
<context>
Existing functions to import:
```python
from airo_qs.evaluation.protocol import FEATS_STRUCT                  # list of column names
from airoq.suite.direct import direct_features                       # direct_features() -> list of column names
from airoq.evalx3.plus import fit_plus, fit_reg, oof_predict, predict_plus, predict_reg
# fit_reg(df, feats, kind, seed, n_jobs=1) -> model; predict_reg(model, df, feats) -> array; oof_predict(df, feats, kind, seed) -> array
# fit_plus(train, kind, seed, n_jobs=1, extra=None) -> dict with "base"; predict_plus(models, df, extra=None) -> dict with "plus"
from airoq.bits4.feedback_ev import feedback_evidence, stream_rank   # stream_rank(mat_ids, seed) -> int array; feedback_evidence(mat_ids, resid, rank, k=3) -> array
from airoq.v4.delta_i import delta_i                                 # delta_i(df, signal_cols, resid_col, control_col, n_boot, seed) -> list of dicts with keys signal, delta_i, lo, hi, n
```
Columns used: split ("train", "val", "test"), E_c, quantum_cost, n_sites, mat_id, base_id, E_uhf, gap_sec, e_k, and the signal columns.
</context>
<files>src/airoq/experiments/gates4a.py (create). Nothing else.</files>
<interface>
```python
SIGNALS_A = ["kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "gap_clip", "k_gain", "k_sigma2", "fe"]

def gate_signals(df) -> pd.DataFrame:
    # return df.assign(gap_clip=np.maximum(df["gap_sec"], 0.07 * df["n_sites"]), k_gain=df["E_uhf"] - df["e_k"])

def ml_star_predict(train, val, seed, n_jobs=1) -> np.ndarray:
    # feats = direct_features(); sfeats = FEATS_STRUCT + ["quantum_cost"]
    # oh = oof_predict(train, feats, "hgb", seed); orf = oof_predict(train, feats, "rf", seed); os_ = oof_predict(train, sfeats, "hgb", seed)
    # ex_tr = {"p_hgb": oh, "p_rf": orf, "p_abs": np.abs(oh - orf), "p_s": os_}
    # mh = fit_plus(train, "hgb", seed, n_jobs, ex_tr); mr = fit_plus(train, "rf", seed, n_jobs, ex_tr); ms = fit_reg(train, sfeats, "hgb", seed, n_jobs)
    # bh = predict_reg(mh["base"], val, feats); br = predict_reg(mr["base"], val, feats); ps = predict_reg(ms, val, sfeats)
    # return predict_plus(mh, val, {"p_hgb": bh, "p_rf": br, "p_abs": np.abs(bh - br), "p_s": ps})["plus"]

def run_gates_a(df, seed=20261007, n_boot=1000, n_jobs=1) -> dict:
    # train = df[df["split"] == "train"].reset_index(drop=True); val = df[df["split"] == "val"].reset_index(drop=True)
    # pred = ml_star_predict(train, val, seed, n_jobs); c = val["quantum_cost"].to_numpy(float)
    # v = gate_signals(val); v["res"] = (val["E_c"].to_numpy(float) - pred) / c; v["ctrl"] = pred / c
    # m = v["mat_id"].to_numpy(); v["fe"] = feedback_evidence(m, v["res"].to_numpy(), stream_rank(m, seed), 3)
    # rows = delta_i(v, SIGNALS_A, "res", "ctrl", n_boot, 778); d = {r["signal"]: r["delta_i"] for r in rows}
    # big(names) = bool(any(abs(d[s]) >= 0.10 for s in names))
    # gate = {"O3": big(["kf_c", "rmax_c", "kf_j", "rmax_j"]), "O5": big(["p0", "gap_clip"]), "O6": big(["k_gain"]), "O11": big(["fe"])}
    # return {"delta_i": rows, "gate_dI": gate, "n_val": int(len(val)), "seed": seed}
```
</interface>
<tests>tests/test_v4_gates4a.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_gates4a.py -q</tests>
<constraints>No new dependencies (numpy, scipy, pandas, joblib, cvxpy and the project modules named above are installed). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 80 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/experiments/gates4a.py; never write test_import.py, test_*.py or any helper. Creating or leaving any file other than src/airoq/experiments/gates4a.py (for example a test_*.py copy or a scratch script) fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
