# AIRO-Q

**AIRO-Q** (Adaptive Intelligent Routing for Optimized Quantum simulations) is a hybrid quantum-classical simulator for aerospace materials, built by **QuAero Labs** for the Conrad Challenge 2026-27.

AIRO-Q splits a material into small regions and decides, region by region, which ones need a quantum solver and which ones a classical method can safely handle. Quantum hardware time is spent only where it changes the answer.

## Results

On a pre-registered, one-time held-out test (4,080 regions from six alloy systems the project had never used, 5 seeds):

| Router | Quantum cost (share of all-quantum) | Critical regions missed |
|---|---:|---:|
| **AIRO-Q** | **24.4%** | **0** |
| Best research-grade ML router | 24.7% | 0 |
| Industry-practice ML router | 69.0% | 4 |
| All regions on quantum hardware | 100% | 0 |

- 76% lower quantum cost than running everything on quantum hardware.
- 65% lower cost than the industry-practice ML router, with zero critical misses against its four.
- AIRO-Q also beat the best research-grade ML router (+0.0028 of all-quantum cost, 95% CI [0.0012, 0.0047]), the first span-program win in versions 1 to 7.

Full write-up: [`docs/FINAL_REPORT_V7.md`](docs/FINAL_REPORT_V7.md).

## How it works

Each region gets three bits:

- **C**: an SDP certificate proves the region is not critical.
- **K**: a Krylov bound proves the region is critical.
- **M**: an ML classifier scores the region above its threshold.

AIRO-Q routes a region to quantum hardware with the span program

```
route = AND( NOT C, OR( K, M ) )
```

Because C only removes regions that are proven safe, AIRO-Q never misses more critical regions than its ML part alone, and never costs more. On the held-out set, the certificate settles 72% of regions in the first check.

## Run the prototype

The prototype is a local web app that shows how every region is routed and compares all routers.

```bash
pip install -r prototype/requirements.txt
python3 prototype/engine.py --build   # fit the models once (a few minutes)
python3 prototype/server.py           # then open http://127.0.0.1:8000
```

The held-out files are not in git. Copy them to `data/heldout/v7/`, or pass `--ho7-dir DIRECTORY`. See [`prototype/README.md`](prototype/README.md) for options, the CSV upload format and every view.

## Repository layout

| Path | Contents |
|---|---|
| `src/airoq/`, `src/airo_qs/` | v7 routing pipeline: signals, SDP bounds, certificate, dataset augmentation |
| `prototype/` | Local web app (engine, server, static front end) |
| `scripts/` | v7 experiments and evaluation jobs (`scripts/v7_dev.py`, `scripts/v7_eval.py`, `scripts/v7_build_ho.sh`) |
| `spec/` | v7 pre-registered acceptance criteria |
| `docs/` | v7 report |
| `data/` | Development data; held-out sets in `data/heldout/` (read-only) |
| `results/` | Evaluation outputs, one folder per version |
| `tests/` | Test suite (`pytest`) |
| `versions/` | Code, tests, specs and reports of v1 to v6 (see `versions/README.md`) |
| `archive/` | Dropped experiments (see `archive/README.md`) |

## Tests

```bash
python3 -m pytest -q
```

## Scope

Current results use regions of 3 to 5 sites, and quantum cost is modelled from circuit runs at IBM's pay-as-you-go price ($1.60 per QPU-second). Next steps are larger regions and a run on real quantum hardware with a partner.

## Team

QuAero Labs: Nikitha (business lead), Sumer (quantum specialist), Neel (strategist and designer).
