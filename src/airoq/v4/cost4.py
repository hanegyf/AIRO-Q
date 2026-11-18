import numpy as np

FLOPS_PER_S = 1e10
PRICE_PAIRS = {"P_lo": (0.02, 1e-3), "P_mid": (0.05, 1e-4), "P_hi": (0.20, 1e-5)}   # (CPU dollars per core-hour, dollars per circuit execution)

def uhf_core_s(uhf_flops):
    return uhf_flops / FLOPS_PER_S

def mp2_core_s(n, Na, Nb):
    return 2 * n * Na * Nb * (n - Na) * (n - Nb) / FLOPS_PER_S

def krylov_core_s(n, Na, Nb):
    return (n ** 5 + 2 * (Na * Nb * (n - Na) * (n - Nb)) ** 2) / FLOPS_PER_S

def cpu_dollars(core_s, p_c):
    return core_s * p_c / 3600

def qpe_executions(lambda1, n, reps=16, l_ref=3, tol=0.07):
    result = reps * np.ceil(4 * np.pi * lambda1 / (tol * n * l_ref))
    if np.ndim(lambda1) == 0 and np.ndim(n) == 0:
        return int(result)
    return result

def probe_cost_ratio(probe_dollars, quantum_cost, p_q):
    return probe_dollars / (quantum_cost * p_q)