import numpy as np


def krylov_moments(H, phi, tiny=1e-14):
    phi = np.asarray(phi, float)
    phi = phi / np.linalg.norm(phi)
    v = np.asarray(H @ phi).ravel()
    mu = float(phi @ v)
    r = v - mu * phi
    s2 = float(r @ r)
    if s2 < tiny:
        return {"mu": mu, "sigma2": s2, "m3": 0.0, "a": 0.0, "e_k": mu}
    m3 = float(r @ np.asarray(H @ r).ravel()) - mu * s2  # third central moment
    a = m3 / s2
    e_k = mu + (a - np.sqrt(a * a + 4 * s2)) / 2  # lowest eigenvalue of the 2x2 Krylov block
    return {"mu": mu, "sigma2": s2, "m3": m3, "a": a, "e_k": float(e_k)}
