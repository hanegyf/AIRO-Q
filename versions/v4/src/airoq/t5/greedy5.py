import heapq
import numpy as np

def greedy_order(gain, cost, ii, jj, kappa) -> np.ndarray:
    n = len(gain)
    nbk = [[] for _ in range(n)]
    for a, b, k in zip(ii, jj, kappa):
        nbk[a].append((int(b), float(k)))
        nbk[b].append((int(a), float(k)))

    bonus = np.zeros(n)
    done = np.zeros(n, bool)
    heap = [(-gain[i] / cost[i], i) for i in range(n)]
    heapq.heapify(heap)
    order = []

    while heap:
        p, i = heapq.heappop(heap)
        if done[i] or not np.isclose(-p, (gain[i] + bonus[i]) / cost[i]): continue
        done[i] = True
        order.append(i)
        for j, k in nbk[i]:
            if not done[j]:
                bonus[j] += k
                heapq.heappush(heap, (-(gain[j] + bonus[j]) / cost[j], j))

    return np.array(order, dtype=np.int64)

def prefix_decisions(order, cost, fracs) -> np.ndarray:
    cum = np.cumsum(np.asarray(cost, float)[order]) / np.sum(cost)
    Z = np.zeros((len(fracs), len(order)), bool)
    for r, f in enumerate(fracs):
        k = int(np.searchsorted(cum, f + 1e-12, side="right"))
        Z[r, order[:k]] = True
    return Z

def tune_prefix(err, fracs, eps_grid) -> np.ndarray:
    return np.array([fracs[np.flatnonzero(err <= eps + 1e-15)[0] if np.flatnonzero(err <= eps + 1e-15).size else -1] for eps in eps_grid])