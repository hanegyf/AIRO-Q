import numpy as np
from sklearn.neighbors import NearestNeighbors

def signature(df) -> list:
    # one tuple per row: (system, prototype, round(float(x_B), 6), int(n_atoms_material))
    return [(row.system, row.prototype, round(float(row.x_B), 6), int(row.n_atoms_material))
            for _, row in df.iterrows()]

def audit(dev, test, feats, tol=1e-6) -> dict:
    X = dev[feats].to_numpy(float)
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd == 0] = 1.0

    # Standardize both development and test sets
    X_dev_standardized = (X - mu) / sd
    X_test_standardized = (test[feats].to_numpy(float) - mu) / sd

    # Find nearest neighbors
    nbrs = NearestNeighbors(n_neighbors=1).fit(X_dev_standardized)
    dist = nbrs.kneighbors(X_test_standardized)[0][:, 0]

    # Identify duplicates
    mask = dist < tol

    # Calculate shared structures
    test_signatures = set(signature(test))
    dev_signatures = set(signature(dev))
    shared = len(test_signatures & dev_signatures)

    return {"n_test": len(test),
            "duplicates": int(mask.sum()),
            "duplicate_share": float(mask.mean()),
            "nearest_min": float(dist.min()),
            "shared_structures": int(shared),
            "passed": bool(mask.sum() == 0 and shared == 0),
            "mask": mask}
