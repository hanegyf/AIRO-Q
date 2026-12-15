import numpy as np

from airoq.spv3.formula import build
from airoq.spv4.amplitude import amplitude_scores


def ecdf_apply(ref, x):
    ref = np.asarray(ref, float)
    r = np.sort(ref[np.isfinite(ref)])  # non-finite reference values are excluded
    x = np.asarray(x, float)
    if r.size == 0:
        return np.where(x == np.inf, 1.0, 0.0)
    out = np.searchsorted(r, np.nan_to_num(x, nan=-np.inf), side="right") / len(r)
    return np.where(x == np.inf, 1.0, np.where(np.isnan(x) | (x == -np.inf), 0.0, out))


def soft_matrix(cand, sig_ref, sig):
    columns = []
    for name in cand["names"]:
        s = cand["bits"][name]["signal"]
        columns.append(ecdf_apply(sig_ref[s], sig[s]))
    return np.column_stack(columns)


def o1_scores(cand, sig_ref, sig):
    P = build(cand["tree"], cand["names"]).to_span_program(len(cand["names"]))
    return amplitude_scores(P, soft_matrix(cand, sig_ref, sig))
