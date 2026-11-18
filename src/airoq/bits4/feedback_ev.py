import numpy as np


def stream_rank(mat_ids, seed):
    mat_ids = np.asarray(mat_ids)
    keys = np.random.default_rng(seed).random(len(mat_ids))
    order = np.lexsort((keys, mat_ids))  # sort by material, then by random key
    rank = np.empty(len(mat_ids), dtype=np.int64)
    prev = None
    pos = 0
    for i in order:
        if prev is None or mat_ids[i] != prev:
            pos = 0  # new material run
        rank[i] = pos
        pos += 1
        prev = mat_ids[i]
    return rank


def feedback_evidence(mat_ids, resid, rank, k=3):
    mat_ids = np.asarray(mat_ids)
    resid = np.asarray(resid, dtype=float)
    rank = np.asarray(rank)
    out = np.zeros(len(mat_ids))
    for m in np.unique(mat_ids):
        rows = np.flatnonzero(mat_ids == m)
        rows = rows[np.argsort(rank[rows], kind="stable")]
        for t, row in enumerate(rows):
            earlier = rows[max(0, t - k):t]  # k most recent earlier regions
            if len(earlier) > 0:
                out[row] = resid[earlier].mean()
    return out
