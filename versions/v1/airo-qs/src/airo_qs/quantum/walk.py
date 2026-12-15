"""Quantum span-program evaluation: walk operator + phase estimation (Qiskit 2.x).

Algorithm (span-program phase-estimation algorithm; see docs/MATH_SPEC.md for derivations)
-------------------------------------------------------------------------------------
Given a span program P (target t in R^d, input vectors = columns of A in R^{d x m}) and a scale alpha > 0:

* H~ = R e_0 + R^m  (basis index 0 is an extra coordinate, indices 1..m are the input vectors)
* A~ = [ t/alpha | A ]  : H~ -> R^d
* K  = ker A~,  X(x) = span{ e_0 } + span{ e_j : literal j is true under x }
* walk operator  U(x) = (2 Pi_K - I)(2 Pi_X(x) - I)
* initial state  |e_0>;   run phase estimation on U(x);   output "accept" iff the measured phase is 0.

Only R_X = 2 Pi_X(x) - I depends on the input x.  It is diagonal:  R_X |0> = |0>,
R_X |j> = (-1)^{b_j} (-1)^{x_{i_j}} |j>  for the literal (x_{i_j} = b_j) of column j.  The factor (-1)^{x_{i_j}} is
produced by ONE call to the phase oracle  O_x |i> = (-1)^{x_i} |i>  (computing i_j into an index register, calling the
oracle, uncomputing).  The input-independent operator R_K = I - 2 Pi_{rowspace(A~)} is a dense reflection built from A~.

The algorithm treats O_x as a black box; ``OracleCall`` stores x only to be able to *simulate* the box.
Query count of one walk step = 1.  The circuit never contains f(x).

Implemented: exact dense small-instance version (R_K as a generic unitary).  Not implemented: the efficient
(poly-log) reflection about ker A~ for formula-shaped programs (Reichardt-Spalek 2008) - theoretically specified only.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.circuit import Gate
from qiskit.circuit.library import DiagonalGate, QFTGate, UnitaryGate

from ..span_program.core import SpanProgram


# --------------------------------------------------------------------------- linear algebra
def extended_matrix(P: SpanProgram, alpha: float) -> np.ndarray:
    """A~ = [ t/alpha | A ]  of shape (d, m+1)."""
    return np.hstack([(P.t / alpha)[:, None], P.A])


def n_qubits_for(dim: int) -> int:
    return max(1, int(np.ceil(np.log2(dim))))


def reflection_about_kernel(Atil: np.ndarray, n_v: int) -> np.ndarray:
    """R_K = 2 Pi_K - I = I - 2 Pi_{row space of A~}, embedded in 2^{n_v} dimensions (identity on padding)."""
    dim = 2**n_v
    _, S, Vt = np.linalg.svd(Atil, full_matrices=False)
    r = int((S > 1e-12 * max(1.0, S[0])).sum())
    Q = Vt[:r].T                                  # orthonormal basis of the row space, (m+1, r)
    R = np.eye(dim)
    R[: Atil.shape[1], : Atil.shape[1]] -= 2.0 * Q @ Q.T
    return R


def reflection_about_X(P: SpanProgram, x, n_v: int) -> np.ndarray:
    """R_X = 2 Pi_X(x) - I  as a diagonal +-1 matrix (padding states are 'available')."""
    diag = np.ones(2**n_v)
    mask = P.available_mask(x)
    diag[1 : 1 + P.m] = np.where(mask, 1.0, -1.0)
    return np.diag(diag)


def walk_matrix(P: SpanProgram, alpha: float, x) -> np.ndarray:
    n_v = n_qubits_for(P.m + 1)
    return reflection_about_kernel(extended_matrix(P, alpha), n_v) @ reflection_about_X(P, x, n_v)


# -------------------------------------------------------------------------------- oracle
class OracleCall(Gate):
    """Black-box phase oracle O_x |i> = (-1)^{x_i} |i> on the index register (stores x only for simulation)."""

    def __init__(self, x, n_idx: int, label: str | None = None):
        self.x = tuple(int(b) for b in x)
        super().__init__("Ox", n_idx, [], label=label)

    def _define(self):
        n = self.num_qubits
        diag = np.ones(2**n)          # index 0 = "no variable" (always +1)
        for i, b in enumerate(self.x):
            if b:
                diag[i + 1] = -1.0    # index i+1 carries variable i
        qc = QuantumCircuit(n, name="Ox")
        qc.append(DiagonalGate(list(diag)), range(n))
        self.definition = qc


# ------------------------------------------------------------------------- circuit builders
@dataclass
class WalkLayout:
    n_v: int
    n_i: int
    m: int
    n_vars: int


def _index_lookup(qc: QuantumCircuit, vec, idx, var: np.ndarray):
    """|j>|y>  ->  |j>|y xor (i_j + 1)>  for j = 1..m  (self-inverse; no query).
    Index value 0 means "no variable" so that |0> (the extra coordinate) and padding states receive no phase."""
    n_v = len(vec)
    for j, v in enumerate(var, start=1):
        bits = [k for k in range(len(idx)) if ((int(v) + 1) >> k) & 1]   # variable i is stored as i+1; 0 = none
        if not bits:
            continue
        zero_ctrl = [k for k in range(n_v) if not ((j >> k) & 1)]
        for k in zero_ctrl:
            qc.x(vec[k])
        for tgt in bits:
            qc.mcx(list(vec), idx[tgt])
        for k in zero_ctrl:
            qc.x(vec[k])


def walk_circuit(P: SpanProgram, alpha: float, oracle: Gate, name: str = "U") -> tuple[QuantumCircuit, WalkLayout]:
    """One application of the walk operator U = R_K R_X on registers (vec, idx).  Exactly one oracle call."""
    if np.any(P.var < 0):
        raise NotImplementedError("free vectors are not needed for routing programs")
    n_v = n_qubits_for(P.m + 1)
    n_i = n_qubits_for(P.n_vars + 1)
    assert oracle.num_qubits == n_i
    vec = QuantumRegister(n_v, "vec")
    idx = QuantumRegister(n_i, "idx")
    qc = QuantumCircuit(vec, idx, name=name)
    # --- R_X : (-1)^{b_j} (-1)^{x_{i_j}}
    _index_lookup(qc, vec, idx, P.var)
    qc.append(oracle, list(idx))                       # <-- the single query
    _index_lookup(qc, vec, idx, P.var)
    dphase = np.ones(2**n_v)
    dphase[1 : 1 + P.m] = np.where(P.val == 1, -1.0, 1.0)
    qc.append(DiagonalGate(list(dphase)), list(vec))
    # --- R_K : input-independent dense reflection
    RK = reflection_about_kernel(extended_matrix(P, alpha), n_v)
    qc.append(UnitaryGate(RK, label="R_K"), list(vec))
    return qc, WalkLayout(n_v, n_i, P.m, P.n_vars)


def qpe_circuit(P: SpanProgram, alpha: float, t_anc: int, x) -> tuple[QuantumCircuit, WalkLayout]:
    """Phase-estimation circuit: ancillas (t_anc) + vec + idx.  Uses 2^t_anc - 1 oracle calls."""
    n_i = n_qubits_for(P.n_vars + 1)
    oracle = OracleCall(x, n_i)
    U, lay = walk_circuit(P, alpha, oracle)
    Ugate = U.to_gate(label="U")
    cU = Ugate.control(1)
    anc = QuantumRegister(t_anc, "anc")
    vec = QuantumRegister(lay.n_v, "vec")
    idx = QuantumRegister(lay.n_i, "idx")
    qc = QuantumCircuit(anc, vec, idx, name="QPE")
    qc.h(anc)
    for k in range(t_anc):
        for _ in range(2**k):
            qc.append(cU, [anc[k]] + list(vec) + list(idx))
    qc.append(QFTGate(t_anc).inverse(), list(anc))
    return qc, lay


def accept_probability_statevector(P: SpanProgram, alpha: float, t_anc: int, x) -> float:
    """Exact probability that the ancilla register reads all-zeros (the 'accept' outcome)."""
    from qiskit.quantum_info import Statevector

    qc, lay = qpe_circuit(P, alpha, t_anc, x)
    sv = Statevector.from_label("0" * qc.num_qubits).evolve(qc)
    probs = sv.probabilities(list(range(t_anc)))      # marginal over the ancilla qubits (qubits 0..t-1)
    return float(probs[0])


# --------------------------------------------------------- exact (matrix) reference of the same quantity
def accept_probability_matrix(P: SpanProgram, alpha: float, t_anc: int, x) -> float:
    """Same probability from the dense walk matrix: sum_l |<l|0>|^2 Fejer(phi_l)  (no circuits)."""
    from scipy.linalg import schur

    U = walk_matrix(P, alpha, x)
    # U is orthogonal (normal): its complex Schur form is diagonal and Z has orthonormal eigenvector columns,
    # which stays correct inside degenerate eigenspaces (np.linalg.eig does not guarantee orthogonality there).
    T, Z = schur(U.astype(complex), output="complex")
    c2 = np.abs(Z[0, :]) ** 2                          # |<z_k|e_0>|^2
    phi = np.angle(np.diag(T))
    T = 2**t_anc
    num = np.sin(T * phi / 2) ** 2
    den = (T**2) * np.sin(phi / 2) ** 2
    ker = np.where(np.abs(np.sin(phi / 2)) < 1e-12, 1.0, num / np.where(den == 0, 1, den))
    return float(np.real(np.sum(c2 * ker)))


def spectral_data(P: SpanProgram, alpha: float, x, theta: float):
    """Return (overlap of |0> with the +1 eigenspace, weight of |0> on eigenphases with |phase| <= theta)."""
    U = walk_matrix(P, alpha, x)
    w, V = np.linalg.eig(U)
    # orthonormalise eigenvectors within degenerate eigenspaces via Schur decomposition of the normal matrix U
    from scipy.linalg import schur

    T, Z = schur(U.astype(complex), output="complex")
    ev = np.diag(T)
    phases = np.angle(ev)
    c2 = np.abs(Z[0, :].conj()) ** 2                   # |<z_k|0>|^2, columns of Z are orthonormal eigenvectors
    plus1 = float(np.sum(c2[np.abs(phases) < 1e-9]))
    window = float(np.sum(c2[np.abs(phases) <= theta + 1e-12]))
    return plus1, window
