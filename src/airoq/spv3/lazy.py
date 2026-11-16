import numpy as np

def group_masks(cand) -> list:
    # [(mask, key), ...] in the order of cand["order"]; mask = sum of (1 << cand["names"].index(b)) for b in group["bits"]; key = group["price"]
    masks = []
    for group in cand["order"]:
        mask = 0
        for b in group["bits"]:
            mask |= (1 << cand["names"].index(b))
        masks.append((mask, group["price"]))
    return masks

def read_cost(cand, tt, k, price) -> np.ndarray:
    # k: int array of bit patterns, any shape (..., N); price: dict key -> float array (N,) or a float
    # n = len(cand["names"]); full = (1 << n) - 1; groups = group_masks(cand)
    # known = full; for mask, _ in groups: known &= ~mask            (python int: the free bits)
    # out = np.zeros(k.shape)
    # for mask, key in groups:
    #     lo = tt[k & known]; hi = tt[k | (full & ~known)]
    #     out += (lo != hi) * price[key]
    #     known |= mask
    # return out

    k = np.asarray(k, dtype=np.int64)
    tt = np.asarray(tt, dtype=bool)

    n = len(cand["names"])
    full = (1 << n) - 1
    groups = group_masks(cand)

    known = full
    for mask, _ in groups:
        known &= ~mask

    out = np.zeros(k.shape)
    for mask, key in groups:
        lo = tt[k & known]
        hi = tt[k | (full & ~known)]
        cost = price[key] if isinstance(price, dict) else price
        out += (lo != hi) * cost
        known |= mask

    return out

def read_counts(cand, tt, k) -> np.ndarray:
    # read_cost with every price equal to 1.0: number of groups read per row
    return read_cost(cand, tt, k, 1.0)