import numpy as np
import pandas as pd

from airo_qs.config import load_config
from airoq.experiments.augment4 import COLS4, augment_dataset4

CFG = load_config("configs/default.yaml")


def small():
    df = pd.read_csv("data/processed/dataset_default.csv.gz")
    return df[df["base_id"].isin([0, 1])].reset_index(drop=True)


def test_augment4_columns_and_physics():
    df = small()
    pick = df.nsmallest(2, "n_sites")[["mat_id", "frag_id"]]
    keys = set(zip(pick["mat_id"], pick["frag_id"]))
    out = augment_dataset4(df, CFG, n_jobs=1, sdp_keys=keys)
    assert len(out) == len(df) and list(out.columns[:len(df.columns)]) == list(df.columns)
    for c in COLS4:
        assert c in out.columns
    assert np.abs(out["E_uhf_rerun4"] - out["E_uhf"]).max() < 1e-8
    assert np.abs(out["e_phi"] - out["E_uhf"]).max() < 1e-7
    assert (out["e0_sector"] >= out["E_ed"] - 1e-8).all()
    assert (out["e_k"] >= out["e0_sector"] - 1e-8).all() and (out["e_k"] <= out["E_uhf"] + 1e-8).all()
    assert ((out["p0"] >= -1e-12) & (out["p0"] <= 1 + 1e-12)).all()
    assert (out["kf_c"] > 0).all() and (out["n_comp"] >= 1).all()
    has = out["e_sdp"].notna()
    assert has.sum() == 2
    assert (out.loc[has, "e_sdp"] <= out.loc[has, "E_ed"] + 1e-6).all()
    assert (out.loc[has, "sdp_time"] > 0).all() and out.loc[~has, "sdp_time"].isna().all()


def test_cols4_list():
    assert COLS4 == ["E_uhf_rerun4", "kf_c", "rmax_c", "kf_j", "rmax_j", "n_comp", "p0", "gap_sec", "e0_sector", "e_phi",
                     "k_mu", "k_sigma2", "k_m3", "k_a", "e_k", "e_sdp", "sdp_time"]
