<objective>Create src/airoq/bits/conformal.py: split-conformal one-sided lower and upper bounds for a regression prediction.</objective>
<context>Calibration data: predictions pred_val and true values y_val on validation rows, optional positive scale per row. The bounds must hold with probability at least 1 - alpha on new exchangeable rows.</context>
<files>src/airoq/bits/conformal.py (create). Nothing else.</files>
<interface>
```python
import math
import numpy as np

def conformal_quantile(scores, alpha) -> float:
    # s = np.sort(np.asarray(scores, float)); n = len(s); k = math.ceil((n + 1) * (1 - alpha) - 1e-12)
    # return math.inf if k > n or n == 0 else float(s[k - 1])

def fit_bounds(pred_val, y_val, alpha, scale_val=None) -> dict:
    # scale = ones if scale_val is None else np.asarray(scale_val, float)
    # q_lo = conformal_quantile((pred_val - y_val) / scale, alpha)     # how far the truth can lie below the prediction
    # q_hi = conformal_quantile((y_val - pred_val) / scale, alpha)     # how far the truth can lie above the prediction
    # return {"q_lo": q_lo, "q_hi": q_hi, "alpha": alpha}

def apply_bounds(pred, bounds, scale=None) -> tuple:
    # scale = ones if None; return (pred - bounds["q_lo"] * scale, pred + bounds["q_hi"] * scale) as numpy arrays
```
</interface>
<tests>tests/test_bits_conformal.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_bits_conformal.py -q</tests>
<constraints>numpy and math only. Convert inputs with np.asarray(..., float). Do not edit tests or any other file. Work only inside the current directory with relative paths. Create NO other file anywhere, not even a temporary script; to check your work run only the acceptance command. Do not copy the spec comments into the code. Style: no section-header comments, no dashed comment lines, spaces around operators and after commas, one blank line after a function ends, no blank line after `def`. Under 70 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
