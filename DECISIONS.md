# Decisions

## User decisions (final, from spec/GOAL.md section 4)
- U1 Comparator: SP* is tested against cost-unaware and cost-aware ML routers; both appear in every table; success is judged against the strongest cost-aware one.
- U2 Oracle and attribution: the orchestrator chooses the oracle, quantum-chemistry solvers allowed, and freezes it before held-out data exists. The gain is treated as equivalent across oracles. Attribution is function-level.
- U3 Outcome: a positive result is wanted; criteria are never relaxed; a negative result is reported honestly with the best hybrid; escalate with evidence if stuck.
- U4 Held-out data is generated after the design freeze, after asking the user (about 2 to 3 hours).

## D1 Oracle: exact diagonalisation of the fragment Hubbard model (FROZEN 2026-11-13, wave 0)

Options considered for the solver that gives the true region energy:

| option | fidelity | cost per region | consistency with cheap solver and cost model | new dependency | verdict |
|---|---|---|---|---|---|
| A. Exact diagonalisation (ED) of the one-orbital Hubbard-type model, reference `simulation/exact.py` | exact for the model; E_c >= 0 to round-off | about 7 ms (110 s for 15,816 regions) | same Hamiltonian as UHF and as the 2n-qubit cost model | none | chosen |
| B. DMRG on the same model | equal to ED at 3 to 6 sites | slower than ED at this size | same | yes (tensor-network library) | rejected: no gain |
| C. Ab initio CCSD(T) or CASCI on 3 to 6 transition-metal atoms (PySCF) | real chemistry, but single-reference coupled cluster is unreliable for open-shell 3d clusters | minutes to hours per region; about 30,000 regions needed | breaks the pipeline: the cheap solver, features and qubit cost model would all need replacing (hundreds of qubits per region) | yes (pyscf) | rejected: infeasible in the 2 to 3 hour data budget and changes the benchmark |
| D. ED of a multi-orbital model | higher model fidelity | up to 24 qubits per region, far slower | needs a new Hamiltonian, UHF and cost model, none tested | none | rejected: untested physics, no comparison with earlier results |
| E. Simulated VQE (3-layer HVA) energy as the label | recovers about 47% of E_c, optimiser-dependent | seconds per region | consistent | qiskit | rejected: noisy labels |

Justification: ED gives noise-free labels for exactly the Hamiltonian that the cheap solver and the cost model use, the code is tested, a fresh dataset builds within the stated budget, and results stay comparable with the postmortem. The user treats the gain as equivalent across oracles, so fidelity to real materials is not what decides; label exactness and feasibility are. Known limit, to be stated in the final report: the system is a model, not a real alloy.

Frozen with it: reference UHF as the cheap solver, reference `quantum_cost_columns` as the cost model, label tolerance 0.07 (diagnostic only).

## D2 Comparator suite and ML* rule (approved 2026-11-13)
Suite CU1 to CU3, CA1 to CA6 and feedback versions (spec/ACCEPTANCE.md section 4). ML* is the cost-aware member with the lowest mean held-out cost over the four targets. Rejected: naming ML* in advance from development data, because a different member could then be stronger on held-out data and the claim "beats the strongest" would be false. Rejected: leaving out the stacked score CA6, because that is the weak-comparator pitfall of the postmortem.

## D3 Held-out design (approved 2026-11-13)
Seed 20261113, same config, all rows test, models fitted on development data. Rejected: splitting the fresh set into train, validation and test, because it shrinks the test set to a quarter and gives no cleaner separation.

## D4 QWEN_SLOTS
QWEN_SLOTS = 2 (measured 2026-11-13 with `python3 scripts/bench_parallel.py --levels 1 2 3 4`). Aggregate tokens per second at N = 1, 2, 3, 4: 40.7, 54.2, 47.5, 54.1; no failures. N = 2 is the smallest level within 90% of the best aggregate speed, and levels above it only queue (slowest request 9.5 s at N = 2 against 18.9 s at N = 4). Raw rows: .orchestration/results/bench_parallel.json.

## D5 Environment (approved 2026-11-13)
The system Python is 3.14.10 with no numpy, pandas, scikit-learn, ase or pytest. Proposal: create `.venv` in the workspace (ignored by git) and install the pinned reference requirements except qiskit, qiskit-aer, matplotlib, networkx and the notebook packages. No package outside reference/airo-qs/requirements.txt.
