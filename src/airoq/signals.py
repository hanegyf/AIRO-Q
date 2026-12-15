# Cheap per-region signals: Anderson skip bound, MP2, UHF multiplicity, HVA/VQE gain, graph, spectral and Krylov moments (bit K).
# Structure refactor (2026-12-15): this module joins 9 small modules. The code of each module follows unchanged,
# under a header with its old path. Only the import lines moved to the top; imports between these modules were removed.

from __future__ import annotations

import itertools

import numpy as np
import scipy.sparse as sp
from scipy.optimize import minimize

from airo_qs.simulation.exact import sector_ground_energy
from airo_qs.simulation.mean_field import _occupied_projector, _energy
from airo_qs.simulation.exact import sector_hamiltonian, spin_operators
from airo_qs.simulation.mean_field import uhf_in_sector
from airo_qs.simulation.mean_field import uhf_ground, occupied_orbitals
from airo_qs.simulation.exact import spin_operators, sector_hamiltonian


# ----- from src/airoq/bits/anderson.py (was module airoq.bits.anderson) -----
MU_GRID = np.linspace(-12.0, 12.0, 193)

def cluster_sector_energies(h, U) -> dict:
    m = len(U)
    result = {}
    for Na in range(m + 1):
        for Nb in range(m + 1):
            result[(Na, Nb)] = float(sector_ground_energy(h, U, Na, Nb))
    return result

def anderson_lower_bound(h, U, N_el, mu_grid=None) -> float:
    h = np.asarray(h, float)
    U = np.asarray(U, float)
    n = len(U)
    if n < 3:
        raise ValueError
    mu = MU_GRID if mu_grid is None else np.asarray(mu_grid, float)
    total = np.zeros(len(mu))
    for k in range(n):
        S = [i for i in range(n) if i != k]
        hk = h[np.ix_(S, S)] / (n - 2)
        hk[np.diag_indices(n - 1)] = np.diag(h)[S] / (n - 1)
        e = cluster_sector_energies(hk, U[S] / (n - 1))
        vals = np.array([[ev - m_ * (Na + Nb) / (n - 1) for (Na, Nb), ev in e.items()] for m_ in mu])   # shape (len(mu), sectors)
        total += vals.min(axis=1)
    return float((total + mu * N_el).max())

def skip_upper_bound(E_uhf, h, U, N_el) -> float:
    return float(E_uhf - anderson_lower_bound(h, U, N_el))


# ----- from src/airoq/bits/mp2.py (was module airoq.bits.mp2) -----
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


# ----- from src/airoq/bits/uhfmult.py (was module airoq.bits.uhfmult) -----
def guess_patterns(n, n_guess, rng) -> list:
    patterns = []
    for g in range(n_guess):
        if g == 0:
            patterns.append(rng.normal(0.0, 1e-3, n))
        elif g == 1:
            patterns.append(np.ones(n))
        else:
            patterns.append(rng.choice([-1.0, 1.0], n))
    return patterns

def scf_from_guess(h, U, Na, Nb, s, max_iter=200, tol=1e-8, damping=0.5) -> tuple:
    h = np.asarray(h, float)
    U = np.asarray(U, float)
    s = np.asarray(s, float)
    shift = 0.5 * float(np.mean(U)) * s
    Pa, _ = _occupied_projector(h + np.diag(shift), Na)
    Pb, _ = _occupied_projector(h - np.diag(shift), Nb)
    e_old = np.inf
    converged = False
    for it in range(max_iter):
        Pa_new, _ = _occupied_projector(h + np.diag(U * np.diag(Pb)), Na)
        Pb_new, _ = _occupied_projector(h + np.diag(U * np.diag(Pa)), Nb)
        e_new = _energy(h, U, Pa_new, Pb_new)
        dP = max(np.abs(Pa_new - Pa).max(), np.abs(Pb_new - Pb).max())
        Pa = (1 - damping) * Pa + damping * Pa_new
        Pb = (1 - damping) * Pb + damping * Pb_new
        if abs(e_new - e_old) < tol and dP < 1e-6:
            converged = True
            break
        e_old = e_new
    Pa_f, _ = _occupied_projector(h + np.diag(U * np.diag(Pb)), Na)
    Pb_f, _ = _occupied_projector(h + np.diag(U * np.diag(Pa)), Nb)      # uses the damped Pa, not Pa_f
    return float(_energy(h, U, Pa_f, Pb_f)), bool(converged)

def multiplicity(h, U, Na, Nb, rng, n_guess=8, etol=1e-6) -> dict:
    h = np.asarray(h, float)
    U = np.asarray(U, float)
    pats = guess_patterns(len(U), n_guess, rng)
    runs = [scf_from_guess(h, U, Na, Nb, s) for s in pats]
    e = np.sort(np.array([r[0] for r in runs]))
    n_distinct = 1 + int((np.diff(e) > etol).sum())
    return {"n_distinct": n_distinct, "spread": float(e[-1] - e[0]), "e_min": float(e[0]), "n_converged": int(sum(r[1] for r in runs))}


# ----- from src/airoq/bits/hva_np.py (was module airoq.bits.hva_np) -----
"""Numpy-only copy of the statevector HVA and VQE of reference airo_qs/quantum/hva.py (qiskit parts left out, code unchanged)."""


def best_initial_determinant(h, U, Na, Nb):
    n = len(U)
    best = (np.inf, None)
    for A in itertools.combinations(range(n), Na):
        for B in itertools.combinations(range(n), Nb):
            e = sum(h[i, i] for i in A) + sum(h[i, i] for i in B) + sum(U[i] for i in set(A) & set(B))
            if e < best[0]:
                best = (e, (A, B))
    A, B = best[1]
    return [i for i in A] + [n + i for i in B]

class SectorHVA:
    """Exact simulation of the HVA circuit inside the (N_up, N_down) sector (dimension <= a few hundred).

    Mathematically identical to simulating ``hva_circuit`` on 2n qubits (checked in tests/test_simulation.py), but about
    10^4 times faster, because every gate of the ansatz conserves particle number.  Each hopping factor is exact:
    with K = c+_i c_j + c+_j c_i (eigenvalues -1, 0, 1), exp(-i a K) = I + (cos a - 1) K^2 - i sin a K.

    ``per_bond=False``: 3 angles per layer (one shared hopping angle, one U angle, one on-site angle).
    ``per_bond=True`` : one hopping angle per bond (shared by both spins) + U + on-site angle per layer.
    """

    def __init__(self, h, U, sector, per_bond: bool = False):
        n = len(U)
        Na, Nb = sector
        self.n, self.sector, self.per_bond = n, sector, per_bond
        da, occ_a, ops_a = spin_operators(n, Na)
        db, occ_b, ops_b = spin_operators(n, Nb)
        self.dets_a, self.dets_b = da, db
        self.da, self.db = len(da), len(db)
        self.H = sector_hamiltonian(h, U, Na, Nb)
        Ia, Ib = sp.identity(self.da, format="csr"), sp.identity(self.db, format="csr")
        self.bonds = [(i, j) for i in range(n) for j in range(i + 1, n) if h[i, j] != 0.0]
        self.hop = []                                              # per bond: list of (h_ij, K, K^2) for the two spins
        for (i, j) in self.bonds:
            terms = []
            for spin in (0, 1):
                ops = ops_a if spin == 0 else ops_b
                K1 = ops[(i, j)] + ops[(j, i)]
                K = sp.kron(K1, Ib, format="csr") if spin == 0 else sp.kron(Ia, K1, format="csr")
                terms.append((float(h[i, j]), K, (K @ K).tocsr()))
            self.hop.append(terms)
        self.diag_U = ((occ_a * np.asarray(U)[None, :]) @ occ_b.T).ravel()
        self.diag_eps = (np.kron(occ_a @ np.diag(h), np.ones(self.db)) + np.kron(np.ones(self.da), occ_b @ np.diag(h)))
        self.index = {(d_a, d_b): ia * self.db + ib for ia, d_a in enumerate(da) for ib, d_b in enumerate(db)}
        self.dim = self.da * self.db

    @property
    def params_per_layer(self) -> int:
        return (len(self.bonds) if self.per_bond else 1) + 2

    def init_state(self, h, U, sector):
        """Computational-basis start (the determinant of lowest diagonal energy)."""
        Na, Nb = sector
        n = len(U)
        qubits = best_initial_determinant(h, U, Na, Nb)
        da = sum(1 << q for q in qubits if q < n)
        db = sum(1 << (q - n) for q in qubits if q >= n)
        psi = np.zeros(self.dim, dtype=complex)
        psi[self.index[(da, db)]] = 1.0
        return psi

    def slater_state(self, Ca: np.ndarray, Cb: np.ndarray) -> np.ndarray:
        """Slater determinant of the given occupied orbitals (columns of Ca, Cb) in this sector's basis."""
        def amps(dets, C):
            out = np.empty(len(dets))
            for k, d in enumerate(dets):
                rows = [i for i in range(self.n) if (d >> i) & 1]
                out[k] = np.linalg.det(C[rows, :]) if rows else 1.0
            return out
        return np.kron(amps(self.dets_a, Ca), amps(self.dets_b, Cb)).astype(complex)

    def state(self, theta, psi0):
        psi = psi0.copy()
        P = self.params_per_layer
        for l in range(len(theta) // P):
            th = theta[P * l: P * (l + 1)]
            a_hop, a_U, a_eps = (th[:-2], th[-2], th[-1]) if self.per_bond else (np.full(len(self.bonds), th[0]), th[1], th[2])
            for ang_b, terms in zip(a_hop, self.hop):
                for hij, K, K2 in terms:
                    ang = ang_b * hij
                    psi = psi + (np.cos(ang) - 1.0) * (K2 @ psi) - 1j * np.sin(ang) * (K @ psi)
            psi = np.exp(-1j * a_U * self.diag_U) * psi
            psi = np.exp(-1j * a_eps * self.diag_eps) * psi
        return psi

    def energy(self, theta, psi0):
        psi = self.state(theta, psi0)
        return float(np.real(np.vdot(psi, self.H @ psi)))

def run_vqe(h, U, sector, L: int, seed: int = 0, maxiter: int = 800, restarts: int = 3, init=None, per_bond: bool = False) -> dict:
    """Noiseless VQE: COBYLA over the ansatz angles, best of several starts.  Energies from exact simulation.

    ``init`` = (Ca, Cb) occupied orbitals of a mean-field determinant to start from (default: best computational-basis
    determinant).  The first start is the all-zero parameter vector, so with an orbital start the result can never be
    worse than the mean-field energy.
    """
    sim = SectorHVA(h, U, sector, per_bond=per_bond)
    psi0 = sim.init_state(h, U, sector) if init is None else sim.slater_state(*init)
    E_start = sim.energy(np.zeros(sim.params_per_layer * L), psi0)
    nfev = {"n": 0}

    def energy(x):
        nfev["n"] += 1
        return sim.energy(x, psi0)

    rng = np.random.default_rng(seed)
    best = None
    for r in range(restarts):
        x0 = np.zeros(sim.params_per_layer * L) if r == 0 else rng.normal(0.0, 0.1, sim.params_per_layer * L)
        res = minimize(energy, x0, method="COBYLA", options={"maxiter": maxiter, "rhobeg": 0.2})
        if best is None or res.fun < best.fun:
            best = res
    return {"E": float(min(best.fun, E_start)), "E_start": float(E_start), "nfev": int(nfev["n"]), "params": best.x.tolist(), "L": L,
            "n_params": int(sim.params_per_layer * L)}


# ----- from src/airoq/bits/vqe1.py (was module airoq.bits.vqe1) -----
def variational_gain(model, sector, E_uhf, scfg, rng, L=1, maxiter=40, restarts=1, start=None):
    # start is None: behave exactly as now (call uhf_in_sector with rng, use its "Ca" and "Cb").
    # start is a tuple (Ca, Cb): do NOT call uhf_in_sector and do NOT touch rng; pass init=(Ca, Cb) to run_vqe.
    if start is None:
        start = uhf_in_sector(model, sector, scfg, rng)
        init = (start["Ca"], start["Cb"])
    else:
        init = start
    res = run_vqe(model.h, model.U, sector, L, maxiter=maxiter, restarts=restarts, init=init)
    return {"v_gain": max(float(E_uhf) - res["E"], 0.0), "E_vqe": res["E"], "nfev": res["nfev"]}


# ----- from src/airoq/bits/signals.py (was module airoq.bits.signals) -----
def region_signals(model, scfg, rng_uhf, rng_extra, vqe_layers=(1,)) -> dict:
    u = uhf_ground(model, scfg, rng_uhf)
    Na, Nb = u["sector"]
    out = {"E_uhf_rerun": u["E"],
           "t_ub": skip_upper_bound(u["E"], model.h, model.U, model.N_el),
           "m_mp2": mp2_correlation(model.h, model.U, u["Pa"], u["Pb"], Na, Nb)}
    g = multiplicity(model.h, model.U, Na, Nb, rng_extra, n_guess=8)
    out["g_count"] = int(g["n_distinct"])
    out["g_spread"] = float(g["spread"])
    start = (occupied_orbitals(u["Pa"], Na), occupied_orbitals(u["Pb"], Nb))
    for L in vqe_layers:
        v = variational_gain(model, u["sector"], u["E"], scfg, rng_extra, L=L, maxiter=40 if L == 1 else 200, restarts=1 if L == 1 else 3, start=start)
        out[f"v_gain{L}"] = float(v["v_gain"])
        out[f"v_nfev{L}"] = int(v["nfev"])
    return out


# ----- from src/airoq/bits4/laplacian.py (was module airoq.bits4.laplacian) -----
def laplacian(W):
    return np.diag(W.sum(axis=1)) - W

def resistance_matrix(L):
    Lp = np.linalg.pinv(L, hermitian=True)
    d = np.diag(Lp)
    return d[:, None] + d[None, :] - 2 * Lp

def graph_signals(h, U):
    h = np.asarray(h, float)
    U = np.asarray(U, float)
    n = len(U)
    t = np.abs(h) * (1 - np.eye(n))
    Wc = t / U.mean()
    Ubar = (U[:, None] + U[None, :]) / 2
    Wj = np.where(t > 0, 4 * t ** 2 / Ubar, 0.0)

    out = {}
    for key, W in (("c", Wc), ("j", Wj)):
        L = laplacian(W)
        Lp = np.linalg.pinv(L, hermitian=True)
        R = resistance_matrix(L)
        out["kf_" + key] = float(n * np.trace(Lp))
        out["rmax_" + key] = float(R[np.triu_indices(n, 1)].max())

    w = np.linalg.eigvalsh(laplacian(Wc))
    out["n_comp"] = int(np.sum(w < 1e-9 * max(1.0, w.max())))
    return out


# ----- from src/airoq/bits4/spectral.py (was module airoq.bits4.spectral) -----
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


# ----- from src/airoq/bits4/krylov.py (was module airoq.bits4.krylov) -----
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
