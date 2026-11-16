import numpy as np

from airo_qs.simulation.exact import sector_ground_energy
from airo_qs.simulation.mean_field import uhf_in_sector
from airoq.bits.hva_np import SectorHVA, run_vqe
from bits_util import rand_model

SCFG = {"uhf_guesses": 4, "uhf_max_iter": 200, "uhf_tol": 1e-8, "max_spin_imbalance": 4}


def test_slater_start_reproduces_uhf_energy_and_vqe_is_variational():
    rng = np.random.default_rng(5)
    for n in (3, 4, 5):
        m = rand_model(rng, n)
        sector = ((m.N_el + 1) // 2, m.N_el // 2)
        u = uhf_in_sector(m, sector, SCFG, np.random.default_rng(1))
        sim = SectorHVA(m.h, m.U, sector)
        psi0 = sim.slater_state(u["Ca"], u["Cb"])
        assert abs(sim.energy(np.zeros(3), psi0) - u["E"]) < 1e-6
        res = run_vqe(m.h, m.U, sector, 1, restarts=1, maxiter=40, init=(u["Ca"], u["Cb"]))
        assert res["E"] <= u["E"] + 1e-9
        assert res["E"] >= sector_ground_energy(m.h, m.U, *sector) - 1e-9

