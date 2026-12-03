import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SEEDS = [20261007, 20261008, 20261009, 20261010, 20261011]
ROUTERS = ["AND", "IND", "full-clf-loso", "full-clf-pooled", "SP-C", "oracle", "all-quantum"]


def region(i, system, crit, c, k, m, ind, ec):
    flags = []
    if crit and 0.07 < ec <= 0.08:
        flags.append("near_threshold")
    if not crit and 0.06 <= ec <= 0.07:
        flags.append("near_below")
    a = (not c) and (k or m)
    if crit and not a:
        flags.append("and_miss")
    if crit and not ind:
        flags.append("ind_miss")
    if a != ind:
        flags.append("disagree")
    if c and ind:
        flags.append("c_veto_of_ind")
    return {"id": f"hb{i:04d}v0:{i % 3}", "mat_id": f"hb{i:04d}v0", "frag_id": i % 3, "base_id": 1000000 + i, "system": system,
            "n_sites": 3 + i % 3, "quantum_cost": 1e6 * (i + 1), "cost_share": (i + 1) / 21.0, "ub_site": None if c is None else (0.05 if c else 0.1),
            "lb_site": 0.08 if k else 0.01, "sec_status": "optimal", "E_c_site": ec, "critical": crit, "C": c, "K": k,
            "m_score": [0.9 if m else 1e-5] * 5, "m_bit": [m] * 5, "and": [a] * 5, "ind_score": [0.8 if ind else 1e-4] * 5, "ind": [ind] * 5,
            "fcp": [m] * 5, "spc": k or not c, "flags": flags}


REGIONS = [region(0, "Ni-W", True, False, True, True, True, 0.12), region(1, "Ni-W", True, False, False, True, False, 0.075),
           region(2, "Ta-W", False, True, False, False, True, 0.02), region(3, "Ta-W", False, False, False, True, True, 0.065),
           region(4, "Ti-Zr", True, False, False, True, True, 0.09), region(5, "Ti-Zr", False, True, False, False, False, 0.01)]


def router_rec(name, cost, misses):
    return {"name": name, "label": name, "family": {"AND": "span", "SP-C": "span", "IND": "industry", "oracle": "reference", "all-quantum": "reference"}.get(name, "research"),
            "total_cost": cost, "total_cost_per_seed": [cost] * 5, "quantum_cost": cost, "sdp_cpu_h": 0.01, "misses_per_seed": misses,
            "max_missed_ec": 0.075 if misses and sum(misses) else None, "recall": 1.0, "precision": 0.8, "routed_frac": 0.5, "waste": 0.1}


class StubStore:
    def __init__(self):
        self.uploads = []

    def meta(self):
        return {"tau": 0.07, "seeds": SEEDS, "formula": "AND = AND(NOT C, OR(K, M))", "prices": {"shot_s": 2.5e-4, "qpu_usd_s": 1.6, "cpu_usd_s": 0.05 / 3600},
                "thresholds": {"m": [1e-3] * 5, "ind": [1e-3] * 5, "fcp": [1e-3] * 5}, "routers": {r: f"{r} router" for r in ROUTERS}}

    def list_datasets(self):
        out = [{"id": "ho7-new", "label": "HO7-new held-out (6 new alloy systems)", "kind": "builtin", "n_regions": 6, "has_labels": True}]
        return out + [{"id": f"upload-{i + 1}", "label": n, "kind": "upload", "n_regions": 6, "has_labels": True} for i, n in enumerate(self.uploads)]

    def summary(self, ds_id):
        if ds_id not in [d["id"] for d in self.list_datasets()]:
            raise KeyError(ds_id)
        costs = {"AND": 0.2442, "IND": 0.6903, "full-clf-loso": 0.2470, "full-clf-pooled": 0.2473, "SP-C": 0.2539, "oracle": 0.1768, "all-quantum": 1.0}
        routers = [router_rec(n, costs[n], [0, 1, 2, 0, 1] if n == "IND" else [0] * 5) for n in ROUTERS]
        per = [{"system": s, "n_regions": 2, "n_critical": 1, "routers": {n: {"total_cost": costs[n], "misses": 4 if (n == "IND" and s == "Ni-W") else 0} for n in ROUTERS}}
               for s in ("Ni-W", "Ta-W", "Ti-Zr")]
        return {"dataset": ds_id, "label": "HO7-new", "n_regions": 6, "n_critical": 3, "has_labels": True, "seeds": SEEDS, "routers": routers, "per_system": per,
                "edge": {"near_threshold": 1, "near_threshold_and_missed": 0, "near_threshold_ind_missed": 5, "near_below": 1, "c_vetoes": 1, "k_forces": 1, "disagree": 2}}

    def regions(self, ds_id):
        self.summary(ds_id)
        return REGIONS

    def upload(self, filename, data):
        if b"e_sec" not in data:
            raise ValueError("missing columns: e_sec")
        self.uploads.append(filename)
        return self.list_datasets()[-1]

    def export_csv(self, ds_id, ids):
        self.summary(ds_id)
        rows = [r for r in REGIONS if not ids or r["id"] in ids]
        return "mat_id,frag_id,e_sec\n" + "".join(f"{r['mat_id']},{r['frag_id']},-1.0\n" for r in rows)


@pytest.fixture(scope="module")
def base():
    from prototype.server import make_server
    srv = make_server(StubStore(), "127.0.0.1", 0)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read()


def test_static(base):
    st, ct, body = get(base + "/")
    assert st == 200 and "text/html" in ct and b"app.js" in body
    for f, kind in (("/app.js", "javascript"), ("/app.css", "text/css")):
        st, ct, _ = get(base + f)
        assert st == 200 and kind in ct
    for bad in ("/nope.html", "/../prototype/server.py", "/%2e%2e/%2e%2e/CLAUDE.md"):
        with pytest.raises(urllib.error.HTTPError) as e:
            get(base + bad)
        assert e.value.code in (400, 403, 404)


def test_api(base):
    st, ct, body = get(base + "/api/meta")
    assert st == 200 and "application/json" in ct and json.loads(body)["tau"] == 0.07
    ds = json.loads(get(base + "/api/datasets")[2])
    assert ds[0]["id"] == "ho7-new"
    s = json.loads(get(base + "/api/datasets/ho7-new/summary")[2])
    assert [r["name"] for r in s["routers"]] == ROUTERS
    assert len(json.loads(get(base + "/api/datasets/ho7-new/regions")[2])) == 6
    with pytest.raises(urllib.error.HTTPError) as e:
        get(base + "/api/datasets/zzz/summary")
    assert e.value.code == 404 and "error" in json.loads(e.value.read())
    st, ct, body = get(base + "/api/datasets/ho7-new/export.csv?ids=" + urllib.request.quote("hb0001v0:1,hb0002v0:2"))
    assert st == 200 and "text/csv" in ct and body.decode().count("\n") == 3


def test_upload(base):
    req = urllib.request.Request(base + "/api/upload", data=b"mat_id,frag_id\n1,2\n", method="POST", headers={"X-Filename": "bad.csv"})
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req, timeout=10)
    assert e.value.code == 400 and "missing columns" in json.loads(e.value.read())["error"]
    req = urllib.request.Request(base + "/api/upload", data=b"mat_id,frag_id,e_sec\n1,2,-1\n", method="POST", headers={"X-Filename": "good.csv"})
    with urllib.request.urlopen(req, timeout=10) as r:
        assert json.loads(r.read())["id"] == "upload-1"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_ui_smoke(base):
    p = subprocess.run(["node", os.path.join(ROOT, "tests", "proto_ui_smoke.js"), base], capture_output=True, text=True, timeout=180)
    print(p.stdout[-3000:], p.stderr[-3000:])
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
