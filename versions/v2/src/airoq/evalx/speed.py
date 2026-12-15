import itertools

import numpy as np

SIGNALS = ("r", "q", "i")
COLUMNS = {"r": (0, 1), "q": (2,), "i": (3,)}


def _f(X):
    return X[:, 0] | (X[:, 1] & (X[:, 2] | X[:, 3]))


def lazy_reads(X, order) -> float:
    X = np.asarray(X, dtype=bool)
    known = np.zeros(4, dtype=bool)
    reads = np.full(len(X), len(order), dtype=float)
    done = np.zeros(len(X), dtype=bool)
    for n, s in enumerate(order, start=1):
        known[list(COLUMNS[s])] = True
        lo = _f(X & known)  # unknown bits as 0
        hi = _f(X | ~known)  # unknown bits as 1
        newly = (lo == hi) & ~done
        reads[newly] = n
        done |= newly
    return float(reads.mean())


def best_order(X) -> tuple:
    return min(itertools.permutations(SIGNALS), key=lambda o: lazy_reads(X, o))


def quantum_reads(frac, reads_per_call) -> float:
    return (np.pi / 2) * np.sqrt(frac) * reads_per_call


def break_even_fraction(classical_reads, reads_per_call) -> float:
    return (2 * classical_reads / (np.pi * reads_per_call)) ** 2


def verdict(sp, ml, tol=0.05) -> str:
    if abs(sp - ml) <= tol * abs(ml):
        return "equal"
    return "lower" if sp < ml else "higher"


def subset_masks(df, u) -> dict:
    e = df["E_c_site"].to_numpy(); sc = df["spin_contamination"].to_numpy(); ci = df["corr_index"].to_numpy()
    q = df["q"].to_numpy(); jw = df["jw_span"].to_numpy(); u = np.asarray(u, dtype=float)
    return {"all": np.ones(len(df), dtype=bool),
            "C1 label boundary": np.abs(e - 0.07) <= 0.014,
            "C2 instability onset": (sc > 1e-6) & (sc <= np.median(sc[sc > 1e-6])),
            "C3 correlation crossover": (ci >= np.quantile(ci, 0.4)) & (ci <= np.quantile(ci, 0.6)),
            "C4 hardest circuits": (q == 12) & (jw >= np.quantile(jw, 0.75)),
            "C5 ML-flat region": u <= np.quantile(u, 0.2)}


def subset_shares(z, e_c, cost, mask, w=None) -> tuple:
    z = np.asarray(z, dtype=bool)
    mask = np.asarray(mask, dtype=bool)
    w = np.ones(len(z)) if w is None else np.asarray(w, dtype=float)
    unrouted = np.sum((w * e_c)[mask & ~z]) / np.sum((w * e_c)[mask])
    routed = np.sum((w * cost)[mask & z]) / np.sum((w * cost)[mask])
    return float(unrouted), float(routed)
