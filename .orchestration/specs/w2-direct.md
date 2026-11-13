<objective>Create src/airoq/suite/direct.py: regressors that predict the region correlation energy E_c directly (comparator CA5).</objective>
<context>
`from airo_qs.evaluation.protocol import FEATS_ALL` is a list of feature column names (strings) present in every dataset DataFrame. Dataset DataFrames also have float columns `E_c` (target, >= 0) and `quantum_cost` (> 0). scikit-learn is installed.
</context>
<files>src/airoq/suite/direct.py (create). Nothing else. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary test script; to check your work run only the acceptance command.</files>
<interface>
```python
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from airo_qs.evaluation.protocol import FEATS_ALL

DIRECT_KINDS = ("hgb", "rf")

def direct_features() -> list:
    return FEATS_ALL + ["quantum_cost"]

def fit_direct(train_df, kind, seed, n_jobs=1):
    # raise KeyError(kind) if kind not in DIRECT_KINDS
    # "hgb": HistGradientBoostingRegressor(max_iter=600, learning_rate=0.05, random_state=seed)
    # "rf":  RandomForestRegressor(n_estimators=300, min_samples_leaf=3, max_features=0.5, n_jobs=n_jobs, random_state=seed)
    # X = train_df[direct_features()].to_numpy(dtype=np.float64); y = train_df["E_c"].to_numpy(dtype=np.float64)
    # return the fitted model

def predict_energy(model, df) -> np.ndarray:
    # predicted E_c per region: np.clip(model.predict(X), 1e-6, None) as float64, X built as in fit_direct

def direct_score(model, df) -> np.ndarray:
    # predict_energy(model, df) / df["quantum_cost"].to_numpy(dtype=np.float64)
```
</interface>
<tests>tests/test_direct.py (exists, do not edit). Acceptance command (about 30 seconds):
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_direct.py -q</tests>
<constraints>No new dependencies. Do not edit tests or any other file. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 50 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
