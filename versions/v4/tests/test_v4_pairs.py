import numpy as np

from airo_qs.config import load_config
from airo_qs.data.dataset import fragment_models
from airoq.t5.pairs import adjacent_pairs, fragment_pairs, material_fragments

CFG = load_config("versions/v4/configs/v4_c4dev.yaml")
BASES = [(0, "Ni-Al", "A1"), (1, "Fe-Cr", "A2"), (2, "Ti-Al", "A3")]


def test_adjacent_pairs_rule():
    frags = [[0, 1], [2, 3], [4]]
    bonds = [(0, 1, 2.5), (1, 2, 2.5), (3, 2, 2.5), (5, 4, 2.5)]
    assert adjacent_pairs(frags, bonds) == [(0, 1)]
    assert adjacent_pairs(frags, bonds + [(4, 0, 2.6), (3, 4, 2.5)]) == [(0, 1), (0, 2), (1, 2)]


def test_material_fragments_match_dataset_partition():
    for b, s, p in BASES:
        ref = {(mid, fi): m for mid, fi, m in fragment_models(CFG, b, s, p)}
        got = 0
        for mat_id, frags, bonds, syms in material_fragments(CFG, b, s, p):
            for fi, members in enumerate(frags):
                assert len(members) == ref[(mat_id, fi)].n
                assert [syms[a] for a in members] == list(ref[(mat_id, fi)].symbols)
                got += 1
        assert got == len(ref)


def test_pair_models_contain_both_regions_and_the_cut():
    n_pairs = 0
    for b, s, p in BASES:
        ref = {(mid, fi): m for mid, fi, m in fragment_models(CFG, b, s, p)}
        for mat_id, fi, fj, pm in fragment_pairs(CFG, b, s, p):
            mi, mj = ref[(mat_id, fi)], ref[(mat_id, fj)]
            ni = mi.n
            assert pm.n == ni + mj.n <= 10
            assert np.allclose(pm.h[:ni, :ni], mi.h) and np.allclose(pm.h[ni:, ni:], mj.h)
            assert np.allclose(pm.U, np.concatenate([mi.U, mj.U]))
            assert np.abs(pm.h[:ni, ni:]).max() > 0
            assert fi < fj
            n_pairs += 1
    assert n_pairs > 20


def test_max_sites_filter():
    b, s, p = BASES[0]
    assert all(pm.n <= 7 for _, _, _, pm in fragment_pairs(CFG, b, s, p, max_sites=7))
