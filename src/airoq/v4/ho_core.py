import numpy as np

from airoq.t4.acq4 import t4_signals
from airoq.t4.charges import charge_matrix, tier_charges
from airoq.v4.agg4 import to_result
from airoq.v4.ml4 import add_v4

A4 = [0.005, 0.010, 0.020, 0.030]
A2 = [0.010, 0.020]

def test_frame(dev):
    # the test rows in the order the runner uses: d = add_v4(t4_signals(dev)); return d[d["split"] == "test"].reset_index(drop=True)
    d = add_v4(t4_signals(dev))
    return d[d["split"] == "test"].reset_index(drop=True)

def core_results(res4, test, seed):
    # T1 result (4 points, no charges)
    t1 = to_result(dict(res4["Z"]), {}, test, A4, "T1", seed)

    # T4 results (2 points per price pair, with tier charges)
    t4 = {}
    for p in res4["prices"]:
        Zp = dict(res4["Z"])
        Zp["CA-ACQ4"] = res4["Z_acq"][p]
        ch = tier_charges(test, p)
        K = Zp["CA-ACQ4"].shape[0]
        extra = {n: charge_matrix(res4["reads"][p][n], ch, K) for n in Zp}
        t4[p] = to_result(Zp, extra, test, A2, "T4", seed, name=p)

    return {"T1": t1, "T4": t4}