import numpy as np

from airoq.bits4.sdp_block import pair_blocks, sdp_lower_bound_block, spin_of, unit_blocks
from airoq.bits4.sdp_maps import pair_list
from airoq.bits4.sdp_rdm import sdp_lower_bound
from bits_util import exact_all_sectors, rand_model


def test_index_blocks():
    n = 3
    assert spin_of(0, n) == 1 and spin_of(n, n) == -1
    pairs = pair_list(2 * n)
    b = pair_blocks(n)
    assert sorted(b) == [-2, 0, 2]
    assert len(b[2]) == len(b[-2]) == 3 and len(b[0]) == 9
    assert sorted(sum(b.values(), [])) == list(range(len(pairs)))
    u = unit_blocks(n)
    assert sorted(u) == [-2, 0, 2] and len(u[0]) == 2 * n * n and len(u[2]) == len(u[-2]) == n * n
    assert sorted(sum(u.values(), [])) == list(range(4 * n * n))


def test_block_bound_equals_full_bound():
    for seed, n in [(1, 2), (2, 3), (3, 3), (4, 4)]:
        m = rand_model(np.random.default_rng(seed), n)
        rb = sdp_lower_bound_block(m.h, m.U, m.N_el)
        rf = sdp_lower_bound(m.h, m.U, m.N_el)
        assert rb["status"] == "optimal" and set(rb) == {"e_lb", "status", "time"}
        assert abs(rb["e_lb"] - rf["e_lb"]) < 1e-5 * max(1.0, abs(rf["e_lb"]))
        assert rb["e_lb"] <= exact_all_sectors(m.h, m.U, m.N_el) + 1e-6
