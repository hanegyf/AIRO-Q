<objective>Create src/airoq/t5/nb4.py: the neighbour-aware pieces of the ML comparator CA-NB4 for test T5 (neighbour aggregates, a gain model with neighbour features, pair features and a coupling (kappa) model).</objective>
<context>
Existing code to import:
```python
from sklearn.ensemble import HistGradientBoostingRegressor
from airoq.suite.direct import direct_features      # direct_features() -> list of feature column names of a region data frame
```
nb: list of neighbour index lists; p: an array of per-region E_c predictions (from the base model), aligned with the rows of the data frame part.
</context>
<files>src/airoq/t5/nb4.py (create). Nothing else.</files>
<interface>
```python
import numpy as np

def neighbour_aggregates(v, nb) -> np.ndarray:
    # v = np.asarray(v, float); rows [sum, max, mean] of v over nb[i], or [0, 0, 0] when nb[i] is empty; return shape (len(nb), 3)

def _gain_X(part, nb, p):
    # return np.column_stack([part[direct_features()].to_numpy(float), np.asarray(p, float), neighbour_aggregates(p, nb)])

def nb_gain_model(train, nb, p, seed):
    # return HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, random_state=seed).fit(_gain_X(train, nb, p), train["E_c"].to_numpy(float))

def nb_gain_predict(model, part, nb, p) -> np.ndarray:
    # return np.clip(model.predict(_gain_X(part, nb, p)), 0.0, None)

def pair_features(part, p, ii, jj) -> np.ndarray:
    # X = part[direct_features()].to_numpy(float); p = np.asarray(p, float)
    # return np.column_stack([X[ii] + X[jj], np.abs(X[ii] - X[jj]), p[ii], p[jj]])

def fit_kappa(Xp, kappa, seed):
    # return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=seed).fit(Xp, np.asarray(kappa, float))

def predict_kappa(model, Xp) -> np.ndarray:
    # return np.clip(model.predict(Xp), 0.0, None)
```
</interface>
<attempt_1_failure>
The previous attempt failed with "NameError: name 'HistGradientBoostingRegressor' is not defined" (nb4.py line 16). The file must start with exactly these imports:
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from airoq.suite.direct import direct_features
</attempt_1_failure>
<tests>tests/test_v4_nb4.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v4_nb4.py -q</tests>
<constraints>numpy plus the imports named above. Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 45 lines.</constraints>
<warning>Use the Write and Edit tools ONLY on src/airoq/t5/nb4.py; never write test_import.py, test_*.py or any helper. Creating or leaving any other file fails the task automatically, even when the tests pass.</warning>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
