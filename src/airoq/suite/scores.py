import numpy as np

SCORE_NAMES = ("CU1", "CU2", "CU3", "CA1", "CA2", "CA3", "CA3A")

def is_cost_aware(name: str) -> bool:
    # True exactly for names starting with "CA"; raise KeyError if name not in SCORE_NAMES
    if name not in SCORE_NAMES:
        raise KeyError(f"Unknown score name: {name}")
    return name.startswith("CA")

def score(name: str, split) -> np.ndarray:
    # returns a new float64 array of shape (N,); raise KeyError if name not in SCORE_NAMES
    if name not in SCORE_NAMES:
        raise KeyError(f"Unknown score name: {name}")

    n = split.df["n_sites"].to_numpy(dtype=np.float64)
    c = split.cost_w

    if name == "CU1":
        return split.ml_s["p"].to_numpy(dtype=np.float64)
    elif name == "CU2":
        return split.ml_a["p"].to_numpy(dtype=np.float64)
    elif name == "CU3":
        return split.ml_a["e_hat"].to_numpy(dtype=np.float64) * n
    elif name == "CA1":
        return split.ml_s["e_hat"].to_numpy(dtype=np.float64) * n / c
    elif name == "CA2":
        return split.ml_a["e_hat"].to_numpy(dtype=np.float64) * n / c
    elif name == "CA3":
        return split.ml_s["p"].to_numpy(dtype=np.float64) * split.ml_s["e_hat"].to_numpy(dtype=np.float64) * n / c
    elif name == "CA3A":
        return split.ml_a["p"].to_numpy(dtype=np.float64) * split.ml_a["e_hat"].to_numpy(dtype=np.float64) * n / c