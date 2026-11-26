# Prototype data contract (shared by tasks proto-engine and proto-web)

The prototype is a local web app. `prototype/engine.py` (task proto-engine) provides class `Store`. `prototype/server.py` (task proto-web) serves `prototype/static/` and a JSON API that calls `Store`. All JSON is plain Python types (no numpy types, no NaN: use null).

Fixed constants: SEEDS = [20261007, 20261008, 20261009, 20261010, 20261011] (v7_dev.SEEDS); TAU = 0.07. "Seed index" s is 0 to 4.

## Store (Python)

```python
class Store:
    def __init__(self, root=".", models_path=None, ho7_dir=None): ...
    def meta(self) -> dict
    def list_datasets(self) -> list[dict]
    def summary(self, ds_id: str) -> dict          # KeyError if ds_id unknown
    def regions(self, ds_id: str) -> list[dict]     # KeyError if ds_id unknown
    def upload(self, filename: str, data: bytes) -> dict   # ValueError(message) on bad input; returns the new dataset entry
    def export_csv(self, ds_id: str, ids: list | None) -> str   # ids None or [] = all regions
```

## HTTP API (server.py)

| Method, path | Response |
|---|---|
| GET / and static files | prototype/static/index.html, app.css, app.js (and any other file in static/) |
| GET /api/meta | Store.meta() |
| GET /api/datasets | Store.list_datasets() |
| GET /api/datasets/{id}/summary | Store.summary(id); 404 {"error": msg} if KeyError |
| GET /api/datasets/{id}/regions | Store.regions(id); 404 as above |
| POST /api/upload | body = raw file bytes, header X-Filename = file name (.csv or .csv.gz). 200 Store.upload(...); 400 {"error": str(e)} on ValueError |
| GET /api/datasets/{id}/export.csv?ids=a,b | text/csv, Content-Disposition attachment; ids comma separated and URL-encoded; absent = all |

Any other exception: 500 {"error": str(e)}. Content-Type application/json; charset=utf-8 for JSON.

## meta()

```json
{"tau": 0.07, "seeds": [20261007, ...], "formula": "AND = AND(NOT C, OR(K, M))",
 "prices": {"shot_s": 2.5e-4, "qpu_usd_s": 1.6, "cpu_usd_s": 1.3889e-05},
 "thresholds": {"m": [5 floats], "ind": [5 floats], "fcp": [5 floats]},
 "routers": {"AND": "description", "IND": "...", "full-clf-loso": "...", "full-clf-pooled": "...", "SP-C": "...", "oracle": "...", "all-quantum": "..."}}
```

## list_datasets()

`[{"id": "ho7-new", "label": "HO7-new held-out (6 new alloy systems)", "kind": "builtin", "n_regions": 4080, "has_labels": true}, {"id": "dev-test", "label": "Dev test split (10 dev systems)", "kind": "builtin", ...}, {"id": "upload-1", "label": "<file name>", "kind": "upload", ...}]`. ho7-new is listed only if its files exist. Upload ids are "upload-1", "upload-2", ... in order.

## summary(id)

```json
{"dataset": "ho7-new", "label": "...", "n_regions": 4080, "n_critical": 841, "has_labels": true, "seeds": [...],
 "routers": [
   {"name": "AND", "label": "AND span program (champion)", "family": "span",
    "total_cost": 0.24415, "total_cost_per_seed": [5 floats], "quantum_cost": 0.24415, "sdp_cpu_h": 2.39,
    "misses_per_seed": [0,0,0,0,0], "max_missed_ec": null, "recall": 1.0, "precision": 0.773, "routed_frac": 0.27, "waste": 0.067}
 ],
 "per_system": [{"system": "Ni-W", "n_regions": 680, "n_critical": 150, "routers": {"AND": {"total_cost": 0.15, "misses": 0}, "IND": {...}, ...}}],
 "edge": {"near_threshold": 297, "near_threshold_and_missed": 0, "near_threshold_ind_missed": 0, "near_below": 120,
          "c_vetoes": 2000, "k_forces": 300, "disagree": 1800}}
```

- routers order: AND, IND, full-clf-loso, full-clf-pooled, SP-C, oracle (only when has_labels), all-quantum. family is one of "span", "industry", "research", "reference".
- Totals are the v7 total cost (spec/ACCEPTANCE_V7.md section 4), mean over the 5 seeds; per_system totals are normalised by that system's all-quantum cost; per_system misses are summed over seeds.
- Without labels: n_critical, misses_per_seed, max_missed_ec, recall, precision, waste and per-system misses are null; oracle is absent; near_threshold* and near_below are null.
- edge (summed over regions, seed index 0 for seed-dependent counts): near_threshold = critical regions with E_c_site in (0.07, 0.08]; near_threshold_and_missed / _ind_missed = misses among them summed over seeds; near_below = non-critical regions with E_c_site in [0.06, 0.07]; c_vetoes = regions with C true and IND routing them (seed 0); k_forces = regions with K true; disagree = regions where AND and IND differ (seed 0).

## regions(id): one record per region, in the dataset's row order

```json
{"id": "hb0129v0:3", "mat_id": "hb0129v0", "frag_id": 3, "base_id": 1000129, "system": "Ni-W", "n_sites": 4,
 "quantum_cost": 8.1e6, "cost_share": 0.00031,
 "ub_site": 0.091, "lb_site": 0.012, "sec_status": "optimal",
 "E_c_site": 0.089, "critical": true,
 "C": false, "K": false,
 "m_score": [5 floats], "m_bit": [5 bools], "and": [5 bools],
 "ind_score": [5 floats], "ind": [5 bools], "fcp": [5 bools], "spc": true,
 "flags": ["ind_miss", "disagree"]}
```

- id = mat_id + ":" + str(frag_id). C = cert column, K = kcert column, spc = route_sp. m_bit[s] = m_score[s] >= thresholds.m[s]; and[s] = (not C) and (K or m_bit[s]); ind[s] = ind_score[s] >= thresholds.ind[s]; fcp = full-clf-pooled routing. full-clf-loso routing equals m_bit (the leaf of AND).
- ub_site, lb_site: null when infinite or NaN. E_c_site and critical: null without labels.
- flags (any subset, in this order): "near_threshold" (critical, E_c_site in (0.07, 0.08]), "near_below" (not critical, E_c_site in [0.06, 0.07]), "and_miss" (critical and not routed by AND on some seed), "ind_miss" (critical and not routed by IND on some seed), "disagree" (and[s] != ind[s] for some seed), "c_veto_of_ind" (C true and ind[s] true for some seed).

## Upload and export format

An upload is one CSV (optionally gzip) with the columns of the merged held-out frame before signals: the columns of an HO aug4 file plus e_sec, sec_status and sec_time (Store exposes the list as `prototype.engine.REQUIRED_COLUMNS`). Label columns (E_ed, E_c_site, critical) are optional. export_csv writes exactly the REQUIRED_COLUMNS plus the label columns that exist, for the chosen regions, so an export can be edited and uploaded again.
