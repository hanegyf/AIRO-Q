import numpy as np
from airo_qs.simulation.exact import spin_operators, sector_hamiltonian

def spin_amplitudes(C) -> np.ndarray:
    n, k = C.shape
    dets, _, _ = spin_operators(n, k)
    amplitudes = []
    for d in dets:
        S = [i for i in range(n) if (d >> i) & 1]
        amp = np.linalg.det(C[S, :]) if k > 0 else 1.0
        amplitudes.append(amp)
    return np.array(amplitudes)

def det_vector(Ca, Cb) -> np.ndarray:
    return np.kron(spin_amplitudes(Ca), spin_amplitudes(Cb))

def spectral_signals(h, U, Ca, Cb, deg_tol=1e-8, gap_cap=10.0) -> dict:
    h, U = np.asarray(h, float), np.asarray(U, float)
    Na, Nb = Ca.shape[1], Cb.shape[1]
    H = sector_hamiltonian(h, U, Na, Nb).toarray()
    w, V = np.linalg.eigh(H)
    phi = det_vector(Ca, Cb)
    e0 = w[0]
    deg = w <= e0 + deg_tol
    p0 = float(np.sum((V[:, deg].T @ phi) ** 2))
    rest = w[~deg]
    gap = float(rest[0] - e0) if rest.size else gap_cap
    gap = min(gap, gap_cap)
    return {"p0": p0, "gap": gap, "e0_sector": float(e0), "e_phi": float(phi @ H @ phi)}