import numpy as np
import pandas as pd
import pytest

from airoq.experiments.t4_dev import load_dev4


def test_load_dev4_replaces_stale_columns(tmp_path):
    dev = pd.DataFrame({"mat_id": ["a", "a", "b"], "frag_id": [0, 1, 0], "E_uhf": [-1.0, -2.0, -3.0], "n_sites": [3, 4, 5],
                        "e_sdp": [np.nan] * 3, "sdp_status": [np.nan] * 3})
    sdp = pd.DataFrame({"mat_id": ["a", "a", "b"], "frag_id": [0, 1, 0], "n_sites": [3, 4, 5], "e_sdp": [-1.5, -2.5, -3.5],
                        "sdp_time": [1.0, 1.0, 1.0], "sdp_status": ["optimal", "optimal_inaccurate", "optimal"]})
    dev.to_csv(tmp_path / "dev.csv", index=False)
    sdp.to_csv(tmp_path / "sdp.csv", index=False)
    d = load_dev4(str(tmp_path / "dev.csv"), str(tmp_path / "sdp.csv"))
    assert "e_sdp_x" not in d and "e_sdp_y" not in d and len(d) == 3
    assert np.allclose(d["e_sdp"], [-1.5, -2.0 - 70000 * 4, -3.5])


def test_load_dev4_missing_rows(tmp_path):
    dev = pd.DataFrame({"mat_id": ["a", "b"], "frag_id": [0, 0], "E_uhf": [-1.0, -3.0], "n_sites": [3, 5]})
    sdp = pd.DataFrame({"mat_id": ["a"], "frag_id": [0], "e_sdp": [-1.5], "sdp_status": ["optimal"]})
    dev.to_csv(tmp_path / "dev.csv", index=False)
    sdp.to_csv(tmp_path / "sdp.csv", index=False)
    with pytest.raises(RuntimeError):
        load_dev4(str(tmp_path / "dev.csv"), str(tmp_path / "sdp.csv"))
