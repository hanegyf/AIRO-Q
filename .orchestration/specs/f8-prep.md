<objective>Edit src/airoq/evalx3/prep.py: give the plus regressors the base predictions of both model kinds, their disagreement and the structure-only prediction as features (out-of-fold on the training rows).</objective>
<files>src/airoq/evalx3/prep.py (edit). Nothing else.</files>
<interface>
Available: `from airoq.evalx3.plus import fit_plus, fit_reg, oof_predict, predict_plus, predict_reg` and `from airoq.suite.direct import direct_features`.
   oof_predict(df, feats, kind, seed) -> array; fit_plus(train, kind, seed, n_jobs=1, extra=None); predict_plus(models, df, extra=None).
In prepare3:
1. Before fitting, build the extra training features (out-of-fold):
       feats = direct_features(); sfeats = FEATS_STRUCT + ["quantum_cost"]
       oh = oof_predict(train, feats, "hgb", seed); orf = oof_predict(train, feats, "rf", seed); os_ = oof_predict(train, sfeats, "hgb", seed)
       ex_tr = {"p_hgb": oh, "p_rf": orf, "p_abs": np.abs(oh - orf), "p_s": os_}
       mh = fit_plus(train, "hgb", seed, n_jobs, ex_tr); mr = fit_plus(train, "rf", seed, n_jobs, ex_tr); ms = fit_reg(train, sfeats, "hgb", seed, n_jobs)
2. A helper inside prepare3 for any frame `part`:
       def extra(part):
           bh = predict_reg(mh["base"], part, feats); br = predict_reg(mr["base"], part, feats); ps = predict_reg(ms, part, sfeats)
           return {"p_hgb": bh, "p_rf": br, "p_abs": np.abs(bh - br), "p_s": ps}
3. Every call predict_plus(mh, X) and predict_plus(mr, X) in prepare3 (including the one used for the conformal q_lo on val) becomes predict_plus(mh, X, extra(X)) and predict_plus(mr, X, extra(X)). ps for a part is extra(part)["p_s"].
The function signals and everything written into the result stay the same.
</interface>
<tests>tests/test_v3_prep.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_prep.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
