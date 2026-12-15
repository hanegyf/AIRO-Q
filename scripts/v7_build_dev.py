# v7 development frame: the v5 dev frame (E.load_dev) plus the measured SDP solve times used by the v7 total cost.
# usage: python3 scripts/v7_build_dev.py OUT.pkl
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, p) for p in ("src", "versions/v1/airo-qs/src", "scripts")]
import v5_eval as E


def _times(df, path, col):
    # one solve time per region key, merged the same way as v5_eval._join (partial rows and duplicate keys dropped)
    side = pd.read_csv(path, usecols=E.KEYS + [col]).dropna(subset=E.KEYS).drop_duplicates(E.KEYS, keep="first")
    side["mat_id"] = side["mat_id"].astype(str)
    side["frag_id"] = side["frag_id"].astype(int)
    out = df[E.KEYS].merge(side, on=E.KEYS, how="left", validate="m:1")
    assert len(out) == len(df)
    return out[col].to_numpy(float)


def build_dev_frame(root=".") -> pd.DataFrame:
    data, sdp, sec = (os.path.join(root, p) for p in E.DEV_PATHS)
    dev = E.load_dev((data, sdp, sec)).reset_index(drop=True)
    dev["sec_time"] = _times(dev, sec, "sec_time")
    t = _times(dev, sdp, "sdp_time")  # the base CSV's own sdp_time column is all NaN
    dev["pqg_time"] = t
    dev["sdp_time"] = t
    dev["critical"] = dev["critical"].astype(bool)
    return dev


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 scripts/v7_build_dev.py OUT.pkl")
    dev = build_dev_frame(ROOT)
    dev.to_pickle(sys.argv[1])
    print(f"{len(dev)} rows, {int(dev['critical'].sum())} critical -> {sys.argv[1]}")


if __name__ == "__main__":
    main()
