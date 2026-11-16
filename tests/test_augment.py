import copy

import numpy as np
import pytest

from airo_qs.config import load_config
from airo_qs.data.dataset import build_dataset
from airoq.experiments.augment import augment_base, augment_dataset

NEW = ["E_uhf_rerun", "t_ub", "m_mp2", "g_count", "g_spread", "v_gain1", "v_nfev1"]


@pytest.fixture(scope="module")
def tiny():
    cfg = copy.deepcopy(load_config("configs/default.yaml"))
    cfg["seed"] = 424242
    cfg["data"]["n_base"] = 3
    return cfg, build_dataset(cfg, n_jobs=1, verbose=False)


def test_augment_base_returns_one_row_per_region(tiny):
    cfg, df = tiny
    b = df.iloc[0]
    rows = augment_base((cfg, int(b.base_id), b.system, b.prototype, (1,)))
    sub = df[df.base_id == b.base_id]
    assert len(rows) == len(sub)
    assert {(r["mat_id"], r["frag_id"]) for r in rows} == set(zip(sub.mat_id, sub.frag_id))
    assert set(rows[0]) == {"mat_id", "frag_id", *NEW}


def test_augmented_dataset_reproduces_uhf_and_respects_the_bounds(tiny):
    cfg, df = tiny
    out = augment_dataset(df, cfg, n_jobs=1)
    assert len(out) == len(df)
    assert list(out.columns) == list(df.columns) + NEW
    assert (out.mat_id.values == df.mat_id.values).all() and (out.frag_id.values == df.frag_id.values).all()
    assert not out[NEW].isna().any().any()
    E_c = (out.E_uhf - out.E_ed).values
    assert np.abs(out.E_uhf_rerun - out.E_uhf).max() < 1e-8
    assert (out.t_ub.values >= E_c - 1e-9).all()
    assert (out.v_gain1.values <= E_c + 1e-9).all()


def test_two_layer_columns_on_request(tiny):
    cfg, df = tiny
    sub = df[df.base_id == df.base_id.iloc[0]].reset_index(drop=True)
    out = augment_dataset(sub, cfg, n_jobs=1, vqe_layers=(1, 2))
    assert list(out.columns) == list(sub.columns) + NEW + ["v_gain2", "v_nfev2"]
    assert (out.v_gain2.values <= (out.E_uhf - out.E_ed).values + 1e-9).all()

