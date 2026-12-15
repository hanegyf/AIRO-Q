import numpy as np

from airoq.feedback.stream import material_groups, route_stream, stream_order


def make(n=300, n_mat=25, seed=0):
    rng = np.random.default_rng(seed)
    mat = rng.integers(0, n_mat, n)
    g = rng.uniform(0.01, 0.5, n)
    e_c = g * rng.uniform(0.5, 1.5, n)
    n_sites = rng.integers(3, 7, n).astype(float)
    cost = rng.uniform(1.0, 9.0, n)
    return mat, g, e_c, n_sites, cost


def slow(decide, g, e_c, n_sites, groups, order, eps, eta, m0):
    lam, rt, rp, up, atoms = 1.0, 0.0, 0.0, 0.0, 0.0
    z = np.zeros(len(g), bool)
    for m in order:
        idx = groups[m]
        zi = decide(idx, lam)
        z[idx] = zi
        for i, r in zip(idx, zi):
            if r:
                rt += e_c[i]
                rp += g[i]
            else:
                up += g[i]
            atoms += n_sites[i]
        kappa = (rt + m0) / (rp + m0)
        lam = min(max(lam * np.exp(-eta * (kappa * up / atoms / eps - 1.0)), 1e-3), 1e3)
    return z


def test_material_groups_and_order():
    groups = material_groups(np.array(["b", "a", "b", "c", "a"]))
    assert [g.tolist() for g in groups] == [[0, 2], [1, 4], [3]]
    o = stream_order(7, 5)
    assert sorted(o.tolist()) == list(range(7))
    assert o.tolist() == np.random.default_rng(5).permutation(7).tolist()


def test_matches_slow_reference_and_static_case():
    mat, g, e_c, n_sites, cost = make()
    groups = material_groups(mat)
    order = stream_order(len(groups), 1)
    s = g / cost
    thr = np.quantile(s, 0.6)
    decide = lambda idx, lam: s[idx] >= thr * lam
    for eps, eta in [(0.01, 0.05), (0.03, 0.2), (0.002, 0.1)]:
        z = route_stream(decide, g, e_c, n_sites, groups, order, eps, eta, m0=1.0)
        assert z.dtype == bool and z.shape == s.shape
        assert np.array_equal(z, slow(decide, g, e_c, n_sites, groups, order, eps, eta, 1.0))
    z0 = route_stream(decide, g, e_c, n_sites, groups, order, 0.01, 0.0, m0=1.0)
    assert np.array_equal(z0, s >= thr)


def test_direction_of_adaptation():
    mat, g, e_c, n_sites, cost = make(seed=2)
    groups = material_groups(mat)
    order = stream_order(len(groups), 3)
    s = g / cost
    thr = np.quantile(s, 0.5)
    decide = lambda idx, lam: s[idx] >= thr * lam
    static = (s >= thr).sum()
    loose = route_stream(decide, g, e_c, n_sites, groups, order, 10.0, 0.2, m0=1.0).sum()
    tight = route_stream(decide, g, e_c, n_sites, groups, order, 1e-4, 0.2, m0=1.0).sum()
    assert loose < static < tight


def test_only_routed_labels_are_read():
    mat, g, e_c, n_sites, cost = make(seed=4)
    groups = material_groups(mat)
    order = stream_order(len(groups), 0)
    s = g / cost
    thr = np.quantile(s, 0.6)
    decide = lambda idx, lam: s[idx] >= thr * lam
    z = route_stream(decide, g, e_c, n_sites, groups, order, 0.01, 0.1, m0=1.0)
    hidden = e_c.copy()
    hidden[~z] = np.nan
    z2 = route_stream(decide, g, hidden, n_sites, groups, order, 0.01, 0.1, m0=1.0)
    assert np.array_equal(z, z2)
