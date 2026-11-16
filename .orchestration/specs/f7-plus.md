<objective>Edit src/airoq/evalx3/plus.py: let the caller add extra feature columns to the plus model, and make the out-of-fold split safe for very few base structures.</objective>
<files>src/airoq/evalx3/plus.py (edit). Nothing else.</files>
<interface>
1. oof_predict: the number of folds becomes min(n_folds, len(bases)) (use it in np.array_split).
2. fit_plus gets a parameter: def fit_plus(train, kind, seed, n_jobs=1, extra=None). extra is None or a dict column name -> array (len(train),).
       extra = {} if extra is None else extra
       plus_feats = feats + NEWF + ["rmax", "smat"] + sorted(extra)
       plus = fit_reg(train.assign(**agg, **extra), plus_feats, kind, seed, n_jobs)
   The returned dict is unchanged in shape (its "plus_feats" now includes the extra names).
3. predict_plus gets a parameter: def predict_plus(models, df, extra=None).
       extra = {} if extra is None else extra
       plus = predict_reg(models["plus"], df.assign(**agg, **extra), models["plus_feats"])
Nothing else changes.
</interface>
<tests>tests/test_v3_plus.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_plus.py -q</tests>
<constraints>Edit only the file named in <files>, only the functions named. Do not edit tests or any other file. Create NO other file anywhere (no scratch or test scripts); the only command you may run is the acceptance command. Add no comments. Keep the existing style, one blank line between functions, file ends with a newline.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
