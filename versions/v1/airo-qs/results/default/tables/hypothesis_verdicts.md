# Hypothesis verdicts (mechanical)

## H1_cost_at_matched_error

```json
{
  "D vs C": {
    "comparator": "vs ML-only (structure features)",
    "verdict": "NOT SUPPORTED",
    "targets_D_cheaper": 1,
    "targets_D_costlier": 2,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.042 [-0.060, -0.025]",
      "0.01": "-0.017 [-0.037, +0.001]",
      "0.02": "+0.005 [+0.001, +0.010]",
      "0.03": "+0.021 [+0.008, +0.036]"
    }
  },
  "D vs C+": {
    "comparator": "vs ML-only (all features, incl. UHF output)",
    "verdict": "NOT SUPPORTED",
    "targets_D_cheaper": 1,
    "targets_D_costlier": 2,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.019 [-0.031, -0.007]",
      "0.01": "+0.010 [-0.009, +0.026]",
      "0.02": "+0.021 [+0.013, +0.029]",
      "0.03": "+0.022 [+0.009, +0.036]"
    }
  },
  "D vs C-grid": {
    "comparator": "vs P-threshold on the same fine grid [post-hoc control]",
    "verdict": "NOT SUPPORTED",
    "targets_D_cheaper": 2,
    "targets_D_costlier": 1,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.043 [-0.061, -0.027]",
      "0.01": "-0.019 [-0.038, -0.001]",
      "0.02": "+0.004 [-0.001, +0.008]",
      "0.03": "+0.020 [+0.005, +0.035]"
    }
  },
  "D vs B2": {
    "comparator": "vs naive tuned single descriptor",
    "verdict": "SUPPORTED",
    "targets_D_cheaper": 4,
    "targets_D_costlier": 0,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.029 [-0.047, -0.012]",
      "0.01": "-0.031 [-0.041, -0.022]",
      "0.02": "-0.090 [-0.113, -0.069]",
      "0.03": "-0.095 [-0.116, -0.077]"
    }
  },
  "D vs D-noML": {
    "comparator": "vs span program without ML bits",
    "verdict": "SUPPORTED",
    "targets_D_cheaper": 4,
    "targets_D_costlier": 0,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.132 [-0.168, -0.098]",
      "0.01": "-0.099 [-0.154, -0.043]",
      "0.02": "-0.133 [-0.158, -0.109]",
      "0.03": "-0.143 [-0.171, -0.117]"
    }
  }
}
```

## H2_fnr_at_equal_budget

```json
{
  "D vs C": {
    "verdict": "NOT SUPPORTED",
    "budgets_D_lower_FNR": 1,
    "budgets_D_higher_FNR": 0,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.032 [-0.048, -0.017]",
      "0.25": "+0.007 [-0.009, +0.024]",
      "0.35": "+0.006 [-0.008, +0.020]",
      "0.5": "-0.000 [-0.005, +0.004]"
    }
  },
  "D vs C+": {
    "verdict": "NOT SUPPORTED",
    "budgets_D_lower_FNR": 1,
    "budgets_D_higher_FNR": 2,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.041 [-0.057, -0.023]",
      "0.25": "+0.014 [-0.003, +0.031]",
      "0.35": "+0.020 [+0.006, +0.036]",
      "0.5": "+0.007 [+0.000, +0.014]"
    }
  },
  "D vs C-grid": {
    "verdict": "SUPPORTED",
    "budgets_D_lower_FNR": 4,
    "budgets_D_higher_FNR": 0,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.066 [-0.082, -0.051]",
      "0.25": "-0.083 [-0.098, -0.068]",
      "0.35": "-0.117 [-0.142, -0.095]",
      "0.5": "-0.008 [-0.014, -0.003]"
    }
  },
  "D vs B2": {
    "verdict": "SUPPORTED",
    "budgets_D_lower_FNR": 4,
    "budgets_D_higher_FNR": 0,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.058 [-0.099, -0.015]",
      "0.25": "-0.120 [-0.156, -0.086]",
      "0.35": "-0.117 [-0.143, -0.093]",
      "0.5": "-0.196 [-0.237, -0.154]"
    }
  },
  "D vs D-noML": {
    "verdict": "SUPPORTED",
    "budgets_D_lower_FNR": 4,
    "budgets_D_higher_FNR": 0,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.134 [-0.186, -0.082]",
      "0.25": "-0.210 [-0.254, -0.167]",
      "0.35": "-0.224 [-0.262, -0.187]",
      "0.5": "-0.179 [-0.221, -0.143]"
    }
  }
}
```

## H3_generalisation

```json
{
  "LOSO: D vs C": {
    "verdict": "SUPPORTED",
    "targets_D_cheaper": 2,
    "targets_D_costlier": 0,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "-0.078 [-0.138, -0.024]",
      "0.20": "-0.080 [-0.143, -0.030]",
      "0.40": "-0.079 [-0.185, +0.009]"
    },
    "regions_of_n": "D cheaper in 26 of 30 (system/target) cells"
  },
  "LOSO: D vs C+": {
    "verdict": "NOT SUPPORTED",
    "targets_D_cheaper": 1,
    "targets_D_costlier": 0,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "-0.042 [-0.089, -0.008]",
      "0.20": "-0.003 [-0.026, +0.026]",
      "0.40": "-0.012 [-0.053, +0.030]"
    },
    "regions_of_n": "D cheaper in 21 of 30 (system/target) cells"
  },
  "LOSO: D vs B2": {
    "verdict": "NOT SUPPORTED",
    "targets_D_cheaper": 1,
    "targets_D_costlier": 0,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "-0.024 [-0.109, +0.037]",
      "0.20": "-0.033 [-0.086, +0.014]",
      "0.40": "-0.037 [-0.072, -0.005]"
    },
    "regions_of_n": "D cheaper in 19 of 28 (system/target) cells"
  },
  "indist: D vs C": {
    "verdict": "DESCRIPTIVE ONLY (2 settings, no meaningful interval)",
    "targets_D_cheaper": 2,
    "targets_D_costlier": 1,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "-0.026 [-0.028, -0.023]",
      "0.20": "-0.006 [-0.007, -0.005]",
      "0.40": "+0.036 [+0.018, +0.055]"
    },
    "regions_of_n": "D cheaper in 4 of 6 (system/target) cells"
  },
  "indist: D vs C+": {
    "verdict": "DESCRIPTIVE ONLY (2 settings, no meaningful interval)",
    "targets_D_cheaper": 0,
    "targets_D_costlier": 2,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "-0.001 [-0.008, +0.007]",
      "0.20": "+0.014 [+0.013, +0.015]",
      "0.40": "+0.051 [+0.033, +0.069]"
    },
    "regions_of_n": "D cheaper in 1 of 6 (system/target) cells"
  },
  "indist: D vs B2": {
    "verdict": "DESCRIPTIVE ONLY (2 settings, no meaningful interval)",
    "targets_D_cheaper": 3,
    "targets_D_costlier": 0,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "-0.010 [-0.010, -0.010]",
      "0.20": "-0.037 [-0.037, -0.037]",
      "0.40": "-0.071 [-0.081, -0.061]"
    },
    "regions_of_n": "D cheaper in 6 of 6 (system/target) cells"
  },
  "shift: D vs C": {
    "verdict": "DESCRIPTIVE ONLY (2 settings, no meaningful interval)",
    "targets_D_cheaper": 2,
    "targets_D_costlier": 1,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "-0.050 [-0.073, -0.028]",
      "0.20": "-0.024 [-0.037, -0.011]",
      "0.40": "+0.021 [+0.014, +0.028]"
    },
    "regions_of_n": "D cheaper in 4 of 6 (system/target) cells"
  },
  "shift: D vs C+": {
    "verdict": "DESCRIPTIVE ONLY (2 settings, no meaningful interval)",
    "targets_D_cheaper": 0,
    "targets_D_costlier": 1,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "-0.017 [-0.056, +0.021]",
      "0.20": "+0.002 [-0.012, +0.015]",
      "0.40": "+0.048 [+0.042, +0.055]"
    },
    "regions_of_n": "D cheaper in 2 of 6 (system/target) cells"
  },
  "shift: D vs B2": {
    "verdict": "DESCRIPTIVE ONLY (2 settings, no meaningful interval)",
    "targets_D_cheaper": 2,
    "targets_D_costlier": 0,
    "n_targets": 3,
    "by_rel_target": {
      "0.10": "+0.000 [-0.019, +0.020]",
      "0.20": "-0.033 [-0.042, -0.025]",
      "0.40": "-0.068 [-0.069, -0.067]"
    },
    "regions_of_n": "D cheaper in 5 of 6 (system/target) cells"
  }
}
```

## H4_resource_aware

```json
{
  "matched-error cost, D-RA vs D (bootstrap)": {
    "verdict": "SUPPORTED",
    "targets_DRA_cheaper": 4,
    "targets_DRA_costlier": 0,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.029 [-0.049, -0.006]",
      "0.01": "-0.060 [-0.072, -0.049]",
      "0.02": "-0.072 [-0.086, -0.059]",
      "0.03": "-0.114 [-0.131, -0.099]"
    }
  },
  "attribution, D-RA vs knapsack without span-program gate": {
    "verdict": "NOT SUPPORTED",
    "targets_gate_cheaper": 0,
    "targets_gate_costlier": 2,
    "n_targets": 4,
    "by_target": {
      "0.005": "+0.036 [+0.013, +0.067]",
      "0.01": "+0.005 [+0.000, +0.011]",
      "0.02": "+0.000 [-0.003, +0.003]",
      "0.03": "-0.000 [-0.004, +0.004]"
    }
  },
  "hardware-constrained settings (descriptive)": {
    "n_pairs": 32,
    "DRA_lower_error_in": 19,
    "DRA_higher_error_in": 1,
    "mean_rel_error_diff_DRA_vs_D": -0.018074845105215197,
    "by_setting_mean_rel_diff": {
      "Q<=10": -0.034383756658896134,
      "Q<=6": 0.0,
      "Q<=8": -0.00980693199422457,
      "Q<=8 & depth<=276": -0.00980693199422457,
      "depth<=190": -0.0014240269179782515,
      "depth<=276": -0.010181852482646626,
      "depth<=366": -0.026949393064916533,
      "none": -0.052045867728834905
    },
    "note": "single ML seed, no confidence interval: counts and means are descriptive"
  }
}
```

## H5_span_program_equals_f

```json
{
  "verdict": "SUPPORTED",
  "truth_table_patterns_checked": 192,
  "dataset_rows_checked": 205608,
  "total_mismatches": 0,
  "consequence": "the span program cannot change a routing decision relative to evaluating f directly; it contributes zero classification accuracy"
}
```

## H6_query_model_theory

```json
{
  "verdict": "THEORY / EXACT SIMULATION (not an empirical test on data)",
  "SDP_adversary_bound": 2.449489917102968,
  "optimised_witness_size_W": 2.4494952773691288,
  "classical_decision_tree_depth_D": 6,
  "queries_one_region": {
    "quantum_QPE_walk": 14,
    "classical_reads": 6
  },
  "queries_M6": {
    "quantum_QPE_walk": 30,
    "classical_reads": 36
  },
  "first_M_where_quantum_below_classical_worst_case": 6
}
```
