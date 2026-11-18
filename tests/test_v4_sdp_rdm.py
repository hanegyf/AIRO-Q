import numpy as np

from airoq.bits4.sdp_rdm import sdp_lower_bound
from bits_util import exact_all_sectors, rand_model


def test_two_electrons_bound_is_exact():
    for seed, n in [(1, 2), (2, 3)]:
        m = rand_model(np.random.default_rng(seed), n)
        r = sdp_lower_bound(m.h, m.U, 2)
        assert r["status"] == "optimal"
        assert abs(r["e_lb"] - exact_all_sectors(m.h, m.U, 2)) < 1e-5


def test_bound_is_below_exact_and_not_trivial():
    for seed, n in [(3, 3), (4, 4), (5, 4)]:
        m = rand_model(np.random.default_rng(seed), n)
        e0 = exact_all_sectors(m.h, m.U, m.N_el)
        r = sdp_lower_bound(m.h, m.U, m.N_el)
        assert r["status"] == "optimal"
        assert r["e_lb"] <= e0 + 1e-6
        assert r["e_lb"] >= e0 - 0.5
        assert set(r) == {"e_lb", "status", "time"} and r["time"] > 0


def test_problem_is_reused_for_same_size():
    rng = np.random.default_rng(9)
    m1, m2 = rand_model(rng, 3), rand_model(rng, 3)
    m2.N_el = m1.N_el
    r1 = sdp_lower_bound(m1.h, m1.U, m1.N_el)
    r2 = sdp_lower_bound(m2.h, m2.U, m2.N_el)
    assert r1["e_lb"] <= exact_all_sectors(m1.h, m1.U, m1.N_el) + 1e-6
    assert r2["e_lb"] <= exact_all_sectors(m2.h, m2.U, m2.N_el) + 1e-6
    assert r1["e_lb"] != r2["e_lb"]
