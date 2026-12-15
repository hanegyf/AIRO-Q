import numpy as np
import hashlib
from sklearn.neighbors import NearestNeighbors

def material_hashes(df, feats) -> set:
    # one hash per material: for each mat_id, X = np.round(group[feats].to_numpy(float), 8); sort the rows of X lexicographically (X[np.lexsort(X.T[::-1])]);
    # hashlib.sha256(X.tobytes()).hexdigest(); return the set of the hashes
    hashes = set()
    for mat_id, group in df.groupby('mat_id'):
        X = np.round(group[feats].to_numpy(float), 8)
        # Sort rows lexicographically
        X = X[np.lexsort(X.T[::-1])]
        # Create hash
        h = hashlib.sha256(X.tobytes()).hexdigest()
        hashes.add(h)
    return hashes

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
    shared_structures = len(material_hashes(test, feats) & material_hashes(dev, feats))

    return {"n_test": len(test),
            "duplicates": int(mask.sum()),
            "duplicate_share": float(mask.mean()),
            "nearest_min": float(dist.min()),
            "shared_structures": int(shared_structures),
            "passed": bool(mask.sum() == 0 and shared_structures == 0),
            "mask": mask}
