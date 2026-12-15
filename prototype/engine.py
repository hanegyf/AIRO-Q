# Prototype routing engine: fits (or loads) the frozen v7 routers once, routes the built-in and uploaded datasets,
# and returns plain-JSON summaries and per-region records (data contract: .orchestration/specs/proto-api.md).
# usage: python3 -m prototype.engine --build   (fit the five seeds, save the model cache, print the thresholds)
import gzip
import io
import math
import os
import sys

import joblib
import numpy as np
import pandas as pd
import sklearn
from joblib import Parallel, delayed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, p) for p in ("src", "versions/v1/airo-qs/src", "scripts", "explore/v7", "explore/v6sp")]
import v5_eval as E
import v7_dev as V
import v7_lib as L
import v7_eval as H
import probe5 as P
from airoq.v5 import certified as C
from airoq.suite.direct import direct_features
from v7_build_dev import build_dev_frame

TAU = 0.07
SEEDS = list(V.SEEDS)
ROUTERS = ["AND", "IND", "full-clf-loso", "full-clf-pooled", "SP-C", "oracle", "all-quantum"]
# raw inputs of add_v5_signals and of certified.features() that are not derived there (with_signals asserts on them)
SIGNAL_INPUTS = ["E_uhf", "e_k", "gap_sec", "kf_c", "rmax_c", "kf_j", "rmax_j", "p0", "k_sigma2", "m_mp2", "g_count", "g_spread", "t_ub"]
REQUIRED_COLUMNS = list(dict.fromkeys(E.KEYS + ["system", "base_id", "n_sites", "quantum_cost"] + direct_features() + SIGNAL_INPUTS + ["e_sec", "sec_status"]))
LABEL_COLUMNS = ["E_ed", "E_c_site", "critical"]
OPTIONAL_EXPORT = ["e_sdp", "sdp_status", "pqg_time"]  # the PQG bound of the dev frame: C and the SDP cost read it when present
# display name: (name v7_lib expects, label, family, description)
INFO = {
    "AND": ("AND", "AND span program (champion)", "span",
            "AND(NOT C, OR(K, M)): skip SDP-certified regions, route Krylov-certified ones, else the research CLF leaf M with its leave-one-system-out zero-miss threshold."),
    "IND": ("ind-pooled", "Industry-practice ML (IND)", "industry",
            "Gradient-boosted classifier on cheap descriptors, fitted on dev train rows, threshold = lowest validation critical score."),
    "full-clf-loso": ("full-clf-loso", "Research CLF, loso threshold", "research",
                      "The M leaf alone: v5 CLF on all research features (fit on train and val), leave-one-system-out zero-miss threshold."),
    "full-clf-pooled": ("full-clf-pooled", "Research CLF, pooled threshold", "research",
                        "v5 CLF on all research features fitted on dev train rows, threshold = lowest validation critical score."),
    "SP-C": ("SP-C", "SP-C certificate program", "span", "OR(K, NOT C): route unless the SDP certifies the region, no ML."),
    "oracle": ("oracle", "Oracle (true labels)", "reference", "Routes exactly the critical regions."),
    "all-quantum": ("all-quantum", "All quantum", "reference", "Routes every region to quantum hardware."),
}


def _num(x):
    # plain JSON float: null for NaN or infinity
    x = float(x)
    return x if math.isfinite(x) else None


def _ind_score(model, df):
    return model.predict_proba(df[direct_features()].to_numpy(float))[:, 1]


def fit_seed(dev, seed) -> dict:
    sp = dev["split"]
    tr, va = dev[sp == "train"], dev[sp == "val"]
    vcrit = va["critical"].to_numpy()
    # IND exactly as v7_dev.ind_fit_score("ind", ...) / ind_member pooled, keeping the model object
    y = tr["critical"].to_numpy(int)
    ind = V.ind_model("ind", seed).fit(tr[direct_features()].to_numpy(float), y, sample_weight=np.where(y == 1, 10.0, 1.0))
    thr_ind = C.thr_zero_miss(_ind_score(ind, va), vcrit)
    # M leaf exactly as v7_dev.leaf: inner leave-one-system-out scores over the train and val rows
    fr = dev[sp.isin(["train", "val"])]
    inner = np.full(len(fr), np.nan)
    sysv = fr["system"].to_numpy()
    for j in pd.unique(sysv):
        own = sysv == j
        (s,) = C.fit_score("clf", fr[~own], [fr[own]], seed)
        inner[own] = s
    thr_m = P.fit_and(fr.reset_index(drop=True), inner)
    m = C._fit("clf", fr, seed)
    fcp = C._fit("clf", tr, seed)  # certified.calibrate("clf", ..., "pooled")
    thr_fcp = C.thr_zero_miss(C._score("clf", fcp, va), vcrit)
    return {"seed": seed, "ind": ind, "m": m, "fcp": fcp, "thr_ind": float(thr_ind), "thr_m": float(thr_m), "thr_fcp": float(thr_fcp)}


def fit_all(dev, jobs=None) -> dict:
    jobs = jobs or int(os.environ.get("AIROQ_JOBS", "4"))
    fits = Parallel(n_jobs=min(jobs, len(SEEDS)))(delayed(fit_seed)(dev, s) for s in SEEDS)
    return {"sklearn": sklearn.__version__, "seeds": SEEDS, "per_seed": fits}


def parse_upload(filename, data) -> pd.DataFrame:
    try:
        if filename.lower().endswith(".gz") or data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
        raw = pd.read_csv(io.BytesIO(data), float_precision="round_trip")  # exact round trip of exported floats
    except Exception as e:
        raise ValueError(f"cannot read CSV: {e}") from e
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError("missing columns: " + ", ".join(missing))
    if len(raw) == 0:
        raise ValueError("the file has no rows")
    raw["mat_id"] = raw["mat_id"].astype(str)
    raw["frag_id"] = raw["frag_id"].astype(int)
    for c in ("sec_time", "pqg_time"):
        if c not in raw.columns:
            raw[c] = 0.0
    if "critical" in raw.columns:
        raw["critical"] = raw["critical"].astype(bool)
    elif "E_c_site" in raw.columns:
        raw["critical"] = raw["E_c_site"].to_numpy(float) > TAU
    return raw


class Store:
    def __init__(self, root=".", models_path=None, ho7_dir=None):
        self.root = os.path.abspath(root)
        self.models_path = models_path or os.path.join(self.root, "prototype", "models", "models.joblib")
        self.ho7_dir = ho7_dir or os.environ.get("AIROQ_HO7_DIR") or os.path.join(self.root, "data", "v7")
        self._dev = None
        self._entries = {}  # id -> {"label", "kind", "load"}; insertion order is the listing order
        self._data = {}  # id -> computed dataset, filled lazily
        self._n_up = 0
        ho = [os.path.join(self.ho7_dir, f) for f in ("ho_new_aug4.csv.gz", "sec_ho_new.csv")]
        if all(os.path.exists(p) for p in ho):
            self._entries["ho7-new"] = {"label": "HO7-new held-out (6 new alloy systems)", "kind": "builtin", "load": lambda: H.load_ho7(*ho)}
        self._entries["dev-test"] = {"label": "Dev test split (10 dev systems)", "kind": "builtin",
                                     "load": lambda: self.dev()[self.dev()["split"] == "test"].reset_index(drop=True)}
        self.models = self._load_models()
        self.thr = {k: np.array([f["thr_" + k] for f in self.models["per_seed"]]) for k in ("m", "ind", "fcp")}

    def dev(self) -> pd.DataFrame:
        if self._dev is None:
            self._dev = build_dev_frame(self.root)
        return self._dev

    def _load_models(self) -> dict:
        if os.path.exists(self.models_path):
            try:
                got = joblib.load(self.models_path)
                if got.get("sklearn") == sklearn.__version__ and got.get("seeds") == SEEDS:
                    return got
            except Exception:
                pass  # unreadable cache: refit below
        got = fit_all(self.dev())
        os.makedirs(os.path.dirname(os.path.abspath(self.models_path)), exist_ok=True)
        joblib.dump(got, self.models_path)
        return got

    def _compute(self, d, label, kind) -> dict:
        # d: frame after E.with_signals; the raw columns are unchanged by it, so d[cols] is the raw merged frame
        d = d.reset_index(drop=True)
        labels = "critical" in d.columns
        cols = REQUIRED_COLUMNS + [c for c in LABEL_COLUMNS + OPTIONAL_EXPORT if c in d.columns] + ["sec_time"]
        if "sec_time" not in d.columns:
            d["sec_time"] = 0.0
        if "pqg_time" not in d.columns:
            d["pqg_time"] = 0.0
        fits = self.models["per_seed"]
        sc = {"m": np.array([C._score("clf", f["m"], d) for f in fits]), "ind": np.array([_ind_score(f["ind"], d) for f in fits]),
              "fcp": np.array([C._score("clf", f["fcp"], d) for f in fits])}
        bit = {k: sc[k] >= self.thr[k][:, None] for k in sc}
        n = len(d)
        crit = d["critical"].to_numpy(bool) if labels else None
        routes = {"AND": [P.r_and(d, sc["m"][s], self.thr["m"][s]) for s in range(len(fits))], "IND": list(bit["ind"]),
                  "full-clf-loso": list(bit["m"]), "full-clf-pooled": list(bit["fcp"]), "SP-C": [d["route_sp"].to_numpy(bool)] * len(fits)}
        if labels:
            routes["oracle"] = [crit] * len(fits)
        routes["all-quantum"] = [np.ones(n, bool)] * len(fits)
        return {"frame": d, "raw": d[cols].copy(), "label": label, "kind": kind, "labels": labels, "scores": sc, "bits": bit,
                "routes": {k: np.array(v) for k, v in routes.items()}, "crit": crit}

    def _get(self, ds_id) -> dict:
        if ds_id not in self._entries:
            raise KeyError(f"unknown dataset: {ds_id}")
        if ds_id not in self._data:
            e = self._entries[ds_id]
            self._data[ds_id] = self._compute(e["load"](), e["label"], e["kind"])
        return self._data[ds_id]

    def _entry(self, ds_id) -> dict:
        g = self._get(ds_id)
        return {"id": ds_id, "label": g["label"], "kind": g["kind"], "n_regions": len(g["frame"]), "has_labels": g["labels"]}

    def meta(self) -> dict:
        return {"tau": TAU, "seeds": SEEDS, "formula": "AND = AND(NOT C, OR(K, M))",
                "prices": {"shot_s": L.SHOT_S, "qpu_usd_s": L.QPU_USD_S, "cpu_usd_s": L.CPU_USD_S},
                "thresholds": {k: [float(x) for x in v] for k, v in self.thr.items()},
                "routers": {k: INFO[k][3] for k in ROUTERS}}

    def list_datasets(self) -> list:
        return [self._entry(k) for k in self._entries]

    def _ec(self, d):
        return d["E_c_site"].to_numpy(float) if "E_c_site" in d.columns else np.full(len(d), np.nan)

    def _router(self, name, rs, g) -> tuple:
        d, crit = g["frame"], g["crit"]
        v7 = INFO[name][0]
        tot = [L.cost_vectors(v7, r, d) for r in rs]
        qd = tot[0][1]
        vec = np.mean([v for v, _ in tot], axis=0)
        qc = d["quantum_cost"].to_numpy(float)
        a = rs.astype(float).mean(axis=0)
        out = {"name": name, "label": INFO[name][1], "family": INFO[name][2], "total_cost": float(vec.sum() / qd.sum()),
               "total_cost_per_seed": [float(v.sum() / qd.sum()) for v, _ in tot],
               "quantum_cost": float(np.mean([qc[r].sum() / qc.sum() for r in rs])),
               "sdp_cpu_h": float(np.mean([L.sdp_seconds(v7, r, d).sum() for r in rs]) / 3600), "misses_per_seed": None,
               "max_missed_ec": None, "recall": None, "precision": None, "routed_frac": float(a.mean()), "waste": None}
        if g["labels"]:
            ec = self._ec(d)
            missed = [crit & ~r for r in rs]
            mx = max([float(np.max(ec[m])) for m in missed if m.any()], default=None)
            out.update({"misses_per_seed": [int(m.sum()) for m in missed], "max_missed_ec": None if mx is None else _num(mx),
                        "recall": float(np.mean([(r & crit).sum() / crit.sum() for r in rs])) if crit.any() else None,
                        "precision": float(np.mean([(r & crit).sum() / max(r.sum(), 1) for r in rs])),
                        "waste": float((qc * a * ~crit).sum() / qc.sum())})
        return out, vec, qd

    def summary(self, ds_id) -> dict:
        g = self._get(ds_id)
        d, crit, labels = g["frame"], g["crit"], g["labels"]
        routers, per_sys = [], []
        vecs = {}
        for name in ROUTERS:
            if name not in g["routes"]:
                continue
            r, vec, qd = self._router(name, g["routes"][name], g)
            routers.append(r)
            vecs[name] = vec
        sysv = d["system"].astype(str).to_numpy()
        for j in sorted(set(sysv)):
            m = sysv == j
            rr = {}
            for name, vec in vecs.items():
                miss = int(sum((crit[m] & ~r[m]).sum() for r in g["routes"][name])) if labels else None
                rr[name] = {"total_cost": float(vec[m].sum() / qd[m].sum()), "misses": miss}
            per_sys.append({"system": j, "n_regions": int(m.sum()), "n_critical": int(crit[m].sum()) if labels else None, "routers": rr})
        cert, k = d["cert"].to_numpy(bool), d["kcert"].to_numpy(bool)
        a0, i0 = g["routes"]["AND"][0], g["routes"]["IND"][0]
        edge = {"near_threshold": None, "near_threshold_and_missed": None, "near_threshold_ind_missed": None, "near_below": None,
                "c_vetoes": int((cert & i0).sum()), "k_forces": int(k.sum()), "disagree": int((a0 != i0).sum())}
        if labels:
            ec = self._ec(d)
            near = crit & (ec > TAU) & (ec <= 0.08)
            edge["near_threshold"] = int(near.sum())
            edge["near_threshold_and_missed"] = int(sum((near & ~r).sum() for r in g["routes"]["AND"]))
            edge["near_threshold_ind_missed"] = int(sum((near & ~r).sum() for r in g["routes"]["IND"]))
            edge["near_below"] = int((~crit & (ec >= 0.06) & (ec <= TAU)).sum())
        return {"dataset": ds_id, "label": g["label"], "n_regions": len(d), "n_critical": int(crit.sum()) if labels else None,
                "has_labels": labels, "seeds": SEEDS, "routers": routers, "per_system": per_sys, "edge": edge}

    def regions(self, ds_id) -> list:
        g = self._get(ds_id)
        d, labels = g["frame"], g["labels"]
        sc, bit, rt = g["scores"], g["bits"], g["routes"]
        cert, k = d["cert"].to_numpy(bool), d["kcert"].to_numpy(bool)
        qc = d["quantum_cost"].to_numpy(float)
        ec = self._ec(d)
        crit = g["crit"] if labels else np.zeros(len(d), bool)
        and_, ind = rt["AND"], bit["ind"]
        flags = [("near_threshold", crit & (ec > TAU) & (ec <= 0.08)), ("near_below", ~crit & (ec >= 0.06) & (ec <= TAU)),
                 ("and_miss", crit & (~and_).any(axis=0)), ("ind_miss", crit & (~ind).any(axis=0)),
                 ("disagree", (and_ != ind).any(axis=0)), ("c_veto_of_ind", cert & ind.any(axis=0))]
        if not labels:
            flags = flags[4:]
        cols = {"mat_id": d["mat_id"].astype(str).tolist(), "frag_id": d["frag_id"].astype(int).tolist(),
                "base_id": d["base_id"].astype(int).tolist(), "system": d["system"].astype(str).tolist(),
                "n_sites": d["n_sites"].astype(int).tolist(), "quantum_cost": qc.tolist(), "cost_share": (qc / qc.sum()).tolist(),
                "ub_site": [_num(x) for x in d["ub_site"]], "lb_site": [_num(x) for x in d["lb_site"]],
                "sec_status": [x if isinstance(x, str) else None for x in d["sec_status"]],
                "E_c_site": [_num(x) for x in ec] if labels else [None] * len(d), "critical": crit.tolist() if labels else [None] * len(d),
                "C": cert.tolist(), "K": k.tolist(), "m_score": sc["m"].T.tolist(), "m_bit": bit["m"].T.tolist(), "and": and_.T.tolist(),
                "ind_score": sc["ind"].T.tolist(), "ind": ind.T.tolist(), "fcp": bit["fcp"].T.tolist(), "spc": d["route_sp"].to_numpy(bool).tolist()}
        fl = np.array([f for _, f in flags]).T
        names = [n for n, _ in flags]
        out = []
        for i in range(len(d)):
            r = {"id": f"{cols['mat_id'][i]}:{cols['frag_id'][i]}"}
            r.update({c: v[i] for c, v in cols.items()})
            r["flags"] = [names[j] for j in np.flatnonzero(fl[i])]
            out.append(r)
        return out

    def upload(self, filename, data) -> dict:
        raw = parse_upload(filename, data)
        try:
            d = E.with_signals(raw, filename)
        except Exception as e:
            raise ValueError(f"cannot compute signals: {e}") from e
        self._n_up += 1
        ds_id = f"upload-{self._n_up}"
        self._entries[ds_id] = {"label": filename, "kind": "upload", "load": None}
        self._data[ds_id] = self._compute(d, filename, "upload")
        return self._entry(ds_id)

    def export_csv(self, ds_id, ids=None) -> str:
        raw = self._get(ds_id)["raw"]
        if ids:
            rid = raw["mat_id"].astype(str) + ":" + raw["frag_id"].astype(int).astype(str)
            unknown = sorted(set(ids) - set(rid))
            if unknown:
                raise KeyError("unknown region ids: " + ", ".join(unknown[:10]))
            raw = raw[rid.isin(set(ids)).to_numpy()]
        return raw.to_csv(index=False)


def main():
    if "--build" not in sys.argv[1:]:
        sys.exit("usage: python3 -m prototype.engine --build")
    path = os.path.join(ROOT, "prototype", "models", "models.joblib")
    if os.path.exists(path):
        os.remove(path)  # --build always refits
    st = Store(root=ROOT, models_path=path)
    print(f"saved {path}")
    for f in st.models["per_seed"]:
        print(f"seed {f['seed']}: thr_m {f['thr_m']:.6g}  thr_ind {f['thr_ind']:.6g}  thr_fcp {f['thr_fcp']:.6g}")


if __name__ == "__main__":
    main()
