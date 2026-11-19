<objective>Create src/airoq/experiments/o2_dev.py: one development seed of oracle O2 (learned span-program geometry): fit A and t on training rows with out-of-fold signals, for a sweep of the witness-size penalty lambda, and report test cost at matched error and the witness size W.</objective>
<context>
Existing functions to import (do not reimplement them):
```python
from airoq.suite.direct import direct_features                  # direct_features() -> feature column names
from airoq.evalx3.plus import fit_reg, oof_predict, predict_reg  # fit_reg(df, feats, kind, seed) kind "hgb" or "rf"; predict_reg(model, df, feats); oof_predict(df, feats, kind, seed)
from airoq.evalx.matched import cost_at_targets, curve, decisions_from_thresholds, tune_score_router
# tune_score_router(score_val, err_w, cost_w, eps_grid) -> thresholds; decisions_from_thresholds(score, thr) -> Z (K, N)
# curve(Z, e_c, n_sites, cost) -> (err, cost_frac); cost_at_targets(err, cost_frac, targets) -> costs
from airoq.spv3.formula import build                            # build(tree, names).to_span_program(len(names)) -> SpanProgram
from airoq.spv4.amplitude import amplitude_scores              # amplitude_scores(P, X) -> scores
from airoq.spv4.learned import fit_geometry, witness_W          # fit_geometry(P0, X, y, lam, maxiter) -> SpanProgram; witness_W(A, t, var, val, n_vars) -> float
from airoq.v4.soft import soft_matrix                           # soft_matrix(cand, sig_ref, sig) -> (rows, n_bits) ECDF soft bits
```
Validation weights as in the v3 harness: err_w = E_c / sum(n_sites), cost_w = quantum_cost / sum(quantum_cost), on validation rows.
</context>
<files>src/airoq/experiments/o2_dev.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

O2_CANDS = ["F0", "F1", "F3", "F3a", "F4", "F6k2", "F7", "F14"]
EPS = [0.002, 0.003, 0.004, 0.006, 0.008, 0.010, 0.013, 0.016, 0.020, 0.025, 0.030, 0.036, 0.042, 0.0005, 0.001, 0.0015]
TARGETS = [0.005, 0.01, 0.02, 0.03]

def part_signals(part, base, rf) -> dict:
    # c = part["quantum_cost"].to_numpy(float); n = part["n_sites"].to_numpy(float); base, rf = np.asarray(base, float), np.asarray(rf, float)
    # return {"r": base / c, "q": rf / c, "u": np.abs(base - rf) / c, "i": part["spin_contamination"].to_numpy(float) * n / c,
    #         "m": part["m_mp2"].to_numpy(float) / c, "g": part["g_spread"].to_numpy(float) / c, "c": part["corr_index"].to_numpy(float) * n / c, "tn": part["t_ub"].to_numpy(float) / c}

def run_o2_seed(dev, cands, seed, lams=(0.0, 0.001, 0.01, 0.1, 1.0), n_fit=2000, maxiter=300) -> dict:
    # tr, va, te = (dev[dev["split"] == s].reset_index(drop=True) for s in ("train", "val", "test")); feats = direct_features()
    # mh, mr = fit_reg(tr, feats, "hgb", seed), fit_reg(tr, feats, "rf", seed)
    # S_tr = part_signals(tr, oof_predict(tr, feats, "hgb", seed), oof_predict(tr, feats, "rf", seed))
    # S_va = part_signals(va, predict_reg(mh, va, feats), predict_reg(mr, va, feats)); S_te likewise with te
    # y = tr["E_c"].to_numpy(float) / tr["quantum_cost"].to_numpy(float)
    # fit = np.random.default_rng(seed).choice(len(tr), min(n_fit, len(tr)), replace=False)
    # err_w = va["E_c"].to_numpy(float) / va["n_sites"].sum(); cost_w = va["quantum_cost"].to_numpy(float) / va["quantum_cost"].sum()
    # rows = []
    # for k, cand in cands.items():
    #     P0 = build(cand["tree"], cand["names"]).to_span_program(len(cand["names"]))
    #     X_tr, X_va, X_te = (soft_matrix(cand, S_tr, S) for S in (S_tr, S_va, S_te))
    #     for lam in lams:
    #         P = fit_geometry(P0, X_tr[fit], y[fit], lam, maxiter)
    #         thr = tune_score_router(amplitude_scores(P, X_va), err_w, cost_w, EPS)
    #         Z = decisions_from_thresholds(amplitude_scores(P, X_te), thr)
    #         costs = cost_at_targets(*curve(Z, te["E_c"].to_numpy(float), te["n_sites"].to_numpy(float), te["quantum_cost"].to_numpy(float)), TARGETS)
    #         rows.append({"cand": k, "lam": float(lam), "costs": [float(v) for v in costs], "W": float(witness_W(P.A, P.t, P.var, P.val, P.n_vars))})
    # return {"seed": seed, "targets": TARGETS, "rows": rows}

def main():
    # argparse: --data (csv), --seeds (ints, default 20261007 .. 20261011), --outdir (default results/v4/o2_dev)
    # cands = {k: yaml.safe_load(open("configs/v3_candidates.yaml"))["candidates"][k] for k in O2_CANDS}
    # for each seed: path = outdir/seed_<seed>.json; skip if it exists; else json.dump(run_o2_seed(...), open(path + ".tmp", "w")) then os.replace(path + ".tmp", path); print("seed", seed, "saved", flush=True)
```
End the file with `if __name__ == "__main__": main()`.
</interface>
<tests>tests/test_v4_o2_dev.py (exists, do not edit; it imports tests/v4_small.py). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_o2_dev.py -q</tests>
<constraints>numpy, pandas, yaml, json, os, argparse plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 75 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/experiments/o2_dev.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
