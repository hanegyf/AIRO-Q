<objective>Create src/airoq/evalx3/leakage.py: near-duplicate leakage audit between the development rows and a test set (scenario S16).</objective>
<context>dev and test are DataFrames with the feature columns feats and the columns system, prototype, x_B, n_atoms_material. A test region is a near-duplicate when its nearest development region, in feature space standardised with the development mean and standard deviation, is closer than tol (Euclidean distance).</context>
<files>src/airoq/evalx3/leakage.py (create). Nothing else.</files>
<interface>
```python
import numpy as np
from sklearn.neighbors import NearestNeighbors

def signature(df) -> list:
    # one tuple per row: (system, prototype, round(float(x_B), 6), int(n_atoms_material))

def audit(dev, test, feats, tol=1e-6) -> dict:
    # X = dev[feats].to_numpy(float); mu = X.mean(axis=0); sd = X.std(axis=0); sd[sd == 0] = 1.0
    # dist = NearestNeighbors(n_neighbors=1).fit((X - mu) / sd).kneighbors((test[feats].to_numpy(float) - mu) / sd)[0][:, 0]
    # mask = dist < tol; shared = number of distinct signatures of test that also occur in dev
    # return {"n_test": len(test), "duplicates": int(mask.sum()), "duplicate_share": float(mask.mean()), "nearest_min": float(dist.min()),
    #         "shared_structures": int(shared), "passed": bool(mask.sum() == 0 and shared == 0), "mask": mask}
```
</interface>
<tests>tests/test_v3_leakage.py (exists, do not edit). Acceptance command:
/home/squid2010/Projects/airo-q-v2/.venv/bin/python -m pytest tests/test_v3_leakage.py -q</tests>
<constraints>Only the imports above. Do not edit tests or any other file. Write the file with the relative path src/airoq/evalx3/leakage.py inside the current directory. Create NO other file anywhere (no scratch, demo or test scripts); the only command you may run is the acceptance command. Do not copy the spec comments into the code. Style: spaces around operators and after commas, one blank line after a function ends, no blank line after `def`, file ends with a newline. Under 25 lines.</constraints>
<stop_conditions>If blocked or the spec is ambiguous, stop and explain; do not improvise an interface.</stop_conditions>
