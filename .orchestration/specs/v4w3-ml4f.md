<objective>Edit src/airoq/v4/ml4.py so that the CA5H+4 model can be fitted with a chosen subset of the v4 features (needed by the T4 comparators CA-ALL4 and CA-ACQ4).</objective>
<context>
Current code in src/airoq/v4/ml4.py (only these lines change):
```python
def v4_extra(part):
    return {f: part[f].to_numpy(float) for f in V4_FEATS}


def fit_predict_plus4(train, val, test, seed, n_jobs=1):
```
Inside fit_predict_plus4 there are exactly two calls `v4_extra(train)` and `v4_extra(part)`.
</context>
<files>src/airoq/v4/ml4.py (edit only the lines named below). Nothing else.</files>
<interface>
1. `def v4_extra(part):` becomes `def v4_extra(part, feats=None):` and its body becomes
   `return {f: part[f].to_numpy(float) for f in (V4_FEATS if feats is None else feats)}`
2. `def fit_predict_plus4(train, val, test, seed, n_jobs=1):` becomes `def fit_predict_plus4(train, val, test, seed, n_jobs=1, feats4=None):`
3. inside fit_predict_plus4, `v4_extra(train)` becomes `v4_extra(train, feats4)` and `v4_extra(part)` becomes `v4_extra(part, feats4)`.
Change nothing else. The defaults keep the current behaviour.
</interface>
<tests>tests/test_v4_ml4_feats.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_ml4_feats.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Style: spaces around operators and after commas.</constraints>
<paths>Edit ONLY the RELATIVE path src/airoq/v4/ml4.py inside your current directory. Never use a path that starts with /home: an edit to the main tree is invisible to the tests and fails the task. Create NO other file, not even a temporary script. Make the four edits, run the acceptance command once, and finish.</paths>
<stop_conditions>If a named line does not exist as shown, stop and explain; do not improvise.</stop_conditions>
