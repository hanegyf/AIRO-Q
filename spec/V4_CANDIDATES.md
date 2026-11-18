# AIRO-Q v4 candidates (appendices A and B of the launch prompt, verbatim)

Copied without changes on 2026-11-18. Corrections and clarifications are in spec/GOAL_V4.md section 7 (errata); this file is not edited.

## Appendix A: oracles

ΔI = partial Spearman correlation of the signal with the residual (E_c/cost minus the ML* prediction), on validation rows. Probe-cost ratio = probe cost / full-solve cost under the frozen cost model.
O1 amplitude oracle: score 1/w₊(s), with w₊(s) = tᵀ(A S² Aᵀ)⁺t and S = diag(signals). Gate: development cost within 0.5% of CA6+.
O2 learned geometry: train A and t on validation-free training rows. Loss = routing loss + λ·W, where W is the witness size; sweep λ to trace quality against query cost. Gate: at λ = 0, within 0.5% of CA6+.
O3 bond graph: weighted Laplacian with c_ij = t_ij/mean(U) and with J_ij = 4t_ij²/U. Signals: R_eff = (e_i − e_j)ᵀL⁺(e_i − e_j) and Kirchhoff index n·tr(L⁺). These equal st-connectivity witness sizes (Belovs and Reichardt 2012; Jeffery and Kimmel 2017; verify the citations). Gate: ΔI ≥ 0.10.
O4 region graph: f_i = A_i or (B_i and OR over neighbours j of A_j), and a critical-cluster connectivity variant. Gate: the coupling term holds at least 10% of total error.
O5 spectral: bits on p₀ = |<Φ_UHF|Ψ₀>|² and on the gap Δ, with phase-estimation cost about (1/p₀) times the evolution time needed to resolve Δ (pre-register the formula). Gate: ΔI ≥ 0.10 and median probe-cost ratio ≤ 0.3.
O6 Krylov: μ = <H>, σ² = <(H−μ)²>, m₃ = <(H−μ)³>, a = m₃/σ²; E_K = μ + (a − sqrt(a² + 4σ²))/2 ≤ E₀; certificate E_UHF − E_K ≥ 0.07·n. Gate: fires on ≥ 20% of critical regions, 0 violations, probe-cost ratio ≤ 0.3.
O7 SDP: 2-RDM lower bound on E₀ with P, Q and G conditions (at most 12 spin-orbitals); safe-skip certificate. Gate: coverage ≥ 10% at 0.07 per site, 0 violations.
O8 approximate span program (Ito and Jeffery): accept if w₊ ≤ λ₁, reject if w₋ ≤ λ₀, otherwise defer to ML* or to a priced oracle. Gate: deferral rate between 10% and 60%, and the decided regions are cheaper than ML* on them.
O9 priced tiers: structure (free), UHF bundle, MP2, Krylov moments, SDP, phase estimation; read the cheapest bit that can complete a 0- or 1-certificate. Gate: at least one tier costs ≥ 3x the tier below it.
O10 material screen: OR_M o f on primitive inputs, about sqrt(M)·W(f) queries against k·M classical reads for ML-k. Gate: ML* depends on k > W(f) primitive inputs.
O11 feedback evidence: bits from regions already solved in the same material; OR over similar solved regions. Comparator: an online ML with the same solved regions. Gate: ΔI ≥ 0.10.

## Appendix B: statistics

Technical: cost fraction at matched error; normalised area under the error-cost curve; regret and percent of the oracle gap closed; per-material error (worst, P95, P99); CVaR95; target-miss rate; realised/target error; validation-to-test gap; seed SD; ΔI per oracle; certificate coverage and violations; probe-cost ratio; deferral rate; witness sizes W₊, W₋, W and Adv±; primitive queries per region (classical lazy, and quantum adversary-optimal); inputs checked for verification; certificate length; decision time; tuned-parameter count.
Business: dollars per material (price sweep); savings against route-everything and against ML*; ROI; break-even budget; risk-weighted cost with a penalty sweep; labels and oracle hours needed to onboard a new chemical system; auditable-decision share; verifiability price; projection to 1e6 regions; dependencies, lines of code and parameters; Pareto chart; recommended router per test and budget.
