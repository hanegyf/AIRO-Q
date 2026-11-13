"""Evaluation metrics: classification, simulation error, quantum cost, bootstrap over base structures."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


def classification_metrics(y: np.ndarray, z: np.ndarray, score: np.ndarray | None = None) -> dict:
    """y = true critical (1), z = routed to quantum (1).  FNR = fraction of critical regions left classical."""
    y = np.asarray(y).astype(bool)
    z = np.asarray(z).astype(bool)
    tp, fp = int((y & z).sum()), int((~y & z).sum())
    fn, tn = int((y & ~z).sum()), int((~y & ~z).sum())
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if (tp + fp and tp + fn and prec + rec > 0) else float("nan")
    out = {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "accuracy": (tp + tn) / max(len(y), 1), "precision": prec, "recall": rec, "f1": f1,
        "fnr": fn / (tp + fn) if tp + fn else float("nan"),
        "fpr": fp / (fp + tn) if fp + tn else float("nan"),
        "fraction_routed": float(z.mean()),
    }
    if score is not None and 0 < y.sum() < len(y):
        out["auroc"] = float(roc_auc_score(y, score))
    return out


def simulation_error(df: pd.DataFrame, z: np.ndarray) -> float:
    """Missed correlation energy per atom: sum of E_c over regions left classical / total atoms (model eV per atom)."""
    z = np.asarray(z).astype(bool)
    return float(df.loc[~z, "E_c"].sum() / df["n_sites"].sum())


def quantum_cost(df: pd.DataFrame, z: np.ndarray, col: str = "quantum_cost") -> float:
    z = np.asarray(z).astype(bool)
    return float(df.loc[z, col].sum())


def cluster_bootstrap_weights(groups: np.ndarray, n_boot: int, seed: int) -> np.ndarray:
    """Multiplicity matrix (n_boot, N): resample *groups* (base structures) with replacement, so that dependent
    variants of one base structure are resampled together."""
    rng = np.random.default_rng(seed)
    uniq, inv = np.unique(groups, return_inverse=True)
    G = len(uniq)
    W = np.zeros((n_boot, len(groups)), dtype=np.float32)
    for b in range(n_boot):
        counts = np.bincount(rng.integers(0, G, G), minlength=G)
        W[b] = counts[inv]
    return W


def ci(x: np.ndarray, alpha: float = 0.05):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return (float("nan"), float("nan"))
    return float(np.quantile(x, alpha / 2)), float(np.quantile(x, 1 - alpha / 2))
