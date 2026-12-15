import numpy as np


def neighbour_or(A, nb):
    return np.array([bool(np.any(A[nb[i]])) if len(nb[i]) else False for i in range(len(nb))], dtype=bool)


def region_graph_route(s, nb, theta_a, theta_b):
    s = np.asarray(s, float)
    A = s >= theta_a
    B = s >= theta_b
    return A | (B & neighbour_or(A, nb))


def cluster_route(s, nb, theta_a, theta_b):
    s = np.asarray(s, float)
    A = s >= theta_a
    B = s >= theta_b
    out = A.copy()
    seen = np.zeros(len(s), bool)
    for start in range(len(s)):
        if not B[start] or seen[start]:
            continue
        comp = []
        stack = [start]
        seen[start] = True
        while stack:  # depth-first walk over B regions only
            i = stack.pop()
            comp.append(i)
            for j in nb[i]:
                if B[j] and not seen[j]:
                    seen[j] = True
                    stack.append(j)
        if A[comp].any():
            out[comp] = True
    return out
