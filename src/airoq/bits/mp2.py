import numpy as np

def uhf_orbitals(h, U, Pa, Pb):
    h = np.asarray(h, float)
    U = np.asarray(U, float)
    Pa = np.asarray(Pa, float)
    Pb = np.asarray(Pb, float)
    ea, Ca = np.linalg.eigh(h + np.diag(U * np.diag(Pb)))
    eb, Cb = np.linalg.eigh(h + np.diag(U * np.diag(Pa)))
    return ea, Ca, eb, Cb

def mp2_correlation(h, U, Pa, Pb, Na, Nb, denom_floor=1e-6) -> float:
    h = np.asarray(h, float)
    U = np.asarray(U, float)
    Pa = np.asarray(Pa, float)
    Pb = np.asarray(Pb, float)
    ea, Ca, eb, Cb = uhf_orbitals(h, U, Pa, Pb)
    n = len(U)
    if Na == 0 or Nb == 0 or Na == n or Nb == n:
        return 0.0
    Xa = Ca[:, :Na, None] * Ca[:, None, Na:]
    Xb = Cb[:, :Nb, None] * Cb[:, None, Nb:]
    v = np.einsum("s,sia,sjb->iajb", U, Xa, Xb)
    d = (ea[Na:][None, :, None, None] - ea[:Na][:, None, None, None]) + (eb[Nb:][None, None, None, :] - eb[:Nb][None, None, :, None])
    return float((v ** 2 / np.maximum(d, denom_floor)).sum())
