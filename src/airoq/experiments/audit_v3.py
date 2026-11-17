import argparse
import json
from pathlib import Path

from airoq.evalx3.leakage import audit
from airoq.suite.direct import direct_features
from airo_qs.data.dataset import load_dataset, save_dataset


def run_audit(dev, tests, feats) -> list:
    # dev has a column "split". fit = dev[dev["split"].isin(["train", "val"])]
    # rows: first {"name": "train_vs_val", **audit(dev[dev["split"] == "train"], dev[dev["split"] == "val"], feats)}
    # then for each name, frame in tests.items(): {"name": name, **audit(fit, frame, feats)}
    # return the list (each dict still holds its "mask")

    fit = dev[dev["split"].isin(["train", "val"])]
    rows = [{"name": "train_vs_val", **audit(dev[dev["split"] == "train"], dev[dev["split"] == "val"], feats)}]

    for name, frame in tests.items():
        rows.append({"name": name, **audit(fit, frame, feats)})

    return rows


def summary(rows) -> list:
    # the rows without the key "mask" (plain Python values)
    return [{k: v for k, v in row.items() if k != "mask"} for row in rows]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dev", required=True)
    parser.add_argument("--tests", nargs="+", required=True)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--dedup-dir", required=True)

    args = parser.parse_args()

    dev = load_dataset(args.dev)
    tests = {Path(p).name: load_dataset(p) for p in args.tests}
    rows = run_audit(dev, tests, direct_features())

    Path(args.dedup_dir).mkdir(parents=True, exist_ok=True)
    for row in rows:
        name = row["name"]
        if row["duplicates"] > 0:
            save_dataset(tests[name][~row["mask"]], Path(args.dedup_dir) / name)

    json.dump(summary(rows), open(args.out_json, "w"), indent=1)
    for row in rows:
        print(
            f"{row['name']}, {row['n_test']}, {row['duplicates']}, {row['shared_structures']}, {row['passed']}"
        )

    if not all(row["passed"] for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()