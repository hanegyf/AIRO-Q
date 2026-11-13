"""ML component: predicts which regions need high-fidelity treatment, with an uncertainty estimate.

Model choice: random forests (scikit-learn).  Reasons: small tabular data (tens of thousands of rows, ~30 features),
no feature scaling needed, built-in ensemble disagreement for uncertainty, out-of-bag predictions for calibration without
touching validation/test data.  A deep network would add nothing here and is deliberately not used.

Outputs per region
  p      calibrated probability that the region is critical (E_c per site above tolerance)
  u      epistemic-style uncertainty = standard deviation of the per-tree probabilities
  e_hat  predicted correlation energy per site (regression head, used to rank regions under a budget)

Leakage control: scalers/calibrators are fitted on the training rows only; isotonic calibration uses the forest's
out-of-bag predictions on the training rows.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.isotonic import IsotonicRegression

LOG_EPS = 1e-3


class CriticalityModel:
    def __init__(self, features: list[str], n_estimators: int = 300, min_samples_leaf: int = 3, seed: int = 0, n_jobs: int = 2):
        self.features = list(features)
        self.clf = RandomForestClassifier(
            n_estimators=n_estimators, min_samples_leaf=min_samples_leaf, max_features="sqrt",
            oob_score=True, random_state=seed, n_jobs=n_jobs,
        )
        self.reg = RandomForestRegressor(
            n_estimators=n_estimators, min_samples_leaf=min_samples_leaf, max_features=0.5,
            random_state=seed + 1, n_jobs=n_jobs,
        )
        self.cal = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)

    def fit(self, df: pd.DataFrame) -> "CriticalityModel":
        X = df[self.features].to_numpy(dtype=np.float32)
        y = df["critical"].to_numpy()
        self.clf.fit(X, y)
        oob = self.clf.oob_decision_function_[:, 1]
        ok = np.isfinite(oob)
        self.cal.fit(oob[ok], y[ok])                       # calibration on train out-of-bag predictions only
        self.reg.fit(X, np.log10(df["E_c_site"].to_numpy() + LOG_EPS))
        return self

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        X = df[self.features].to_numpy(dtype=np.float32)
        tree_p = np.stack([t.predict_proba(X)[:, 1] for t in self.clf.estimators_], axis=0)
        raw = tree_p.mean(axis=0)
        out = pd.DataFrame(index=df.index)
        out["p"] = self.cal.predict(raw)
        out["p_raw"] = raw
        out["u"] = tree_p.std(axis=0)
        out["e_hat"] = np.clip(10 ** self.reg.predict(X) - LOG_EPS, 0.0, None)
        return out
