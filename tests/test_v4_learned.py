import numpy as np

from airo_qs.span_program import And, Leaf, Or
from airoq.spv4.amplitude import amplitude_scores
from airoq.spv4.learned import fit_geometry, pack, routing_loss, unpack, witness_W


def setup():
    P = Or(Leaf(0), And(Leaf(1), Leaf(2))).to_span_program(3)
    rng = np.random.default_rng(0)
    X = rng.uniform(0.05, 1.0, (400, 3))
    Pt = Or(Leaf(0, 1, 0.5), And(Leaf(1, 1, 1.5), Leaf(2, 1, 1.2))).to_span_program(3)
    y = amplitude_scores(Pt, X) * np.exp(0.05 * rng.normal(size=400))
    return P, X, y


def test_pack_roundtrip():
    P, _, _ = setup()
    A, t = unpack(pack(P.A, P.t), *P.A.shape)
    assert np.allclose(A, P.A) and np.allclose(t, P.t)


def test_loss_and_witness():
    P, X, y = setup()
    assert 0.0 <= routing_loss(P.A, P.t, P.var, P.val, X, y) <= 2.0
    assert np.isclose(routing_loss(P.A, P.t, P.var, P.val, X, amplitude_scores(P, X)), 0.0, atol=1e-9)
    assert np.isclose(witness_W(P.A, P.t, P.var, P.val, 3), P.witness_sizes()[2])


def test_fit_improves_loss_and_keeps_structure():
    P, X, y = setup()
    Q = fit_geometry(P, X, y, lam=0.0, maxiter=400)
    assert np.array_equal(Q.var, P.var) and np.array_equal(Q.val, P.val) and Q.A.shape == P.A.shape
    assert routing_loss(Q.A, Q.t, Q.var, Q.val, X, y) < routing_loss(P.A, P.t, P.var, P.val, X, y) - 1e-4


def test_large_lambda_does_not_increase_witness_size():
    P, X, y = setup()
    Q = fit_geometry(P, X, y, lam=1e4, maxiter=200)
    assert witness_W(Q.A, Q.t, Q.var, Q.val, 3) <= witness_W(P.A, P.t, P.var, P.val, 3) + 1e-3
