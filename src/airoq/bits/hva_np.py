"""Numpy-only copy of the statevector HVA and VQE of reference airo_qs/quantum/hva.py (qiskit parts left out, code unchanged)."""
from __future__ import annotations

import itertools

import numpy as np
import scipy.sparse as sp
from scipy.optimize import minimize

from airo_qs.simulation.exact import sector_hamiltonian, spin_operators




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

