import math
import numpy as np


def conformal_quantile(scores, alpha) -> float:
    s = np.sort(np.asarray(scores, float))
    n = len(s)
    k = math.ceil((n + 1) * (1 - alpha) - 1e-12)
    if n == 0 or k > n:
        return math.inf
    if k < 1:
        return -math.inf
    return float(s[k - 1])


def fit_bounds(pred_val, y_val, alpha, scale_val=None) -> dict:
    pred_val = np.asarray(pred_val, float)
    y_val = np.asarray(y_val, float)
    scale = np.ones_like(pred_val) if scale_val is None else np.asarray(scale_val, float)
    q_lo = conformal_quantile((pred_val - y_val) / scale, alpha)
    q_hi = conformal_quantile((y_val - pred_val) / scale, alpha)
    return {"q_lo": q_lo, "q_hi": q_hi, "alpha": alpha}


def apply_bounds(pred, bounds, scale=None) -> tuple:
    pred = np.asarray(pred, float)
    scale = np.ones_like(pred) if scale is None else np.asarray(scale, float)
    lo = pred - bounds["q_lo"] * scale
    hi = pred + bounds["q_hi"] * scale
    return (lo, hi)
