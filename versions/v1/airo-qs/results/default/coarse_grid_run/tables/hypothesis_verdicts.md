# Hypothesis verdicts (mechanical)

## H1_cost_at_matched_error

```json
{
  "D vs C": {
    "comparator": "vs ML-only (structure features)",
    "verdict": "NOT SUPPORTED",
    "targets_D_cheaper": 1,
    "targets_D_costlier": 1,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.041 [-0.059, -0.024]",
      "0.01": "-0.011 [-0.035, +0.011]",
      "0.02": "+0.003 [-0.001, +0.008]",
      "0.03": "+0.046 [+0.032, +0.062]"
    }
  },
  "D vs C+": {
    "comparator": "vs ML-only (all features, incl. UHF output)",
    "verdict": "NOT SUPPORTED",
    "targets_D_cheaper": 1,
    "targets_D_costlier": 2,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.018 [-0.031, -0.007]",
      "0.01": "+0.015 [-0.007, +0.037]",
      "0.02": "+0.019 [+0.010, +0.027]",
      "0.03": "+0.046 [+0.031, +0.063]"
    }
  },
  "D vs B2": {
    "comparator": "vs naive tuned single descriptor",
    "verdict": "SUPPORTED",
    "targets_D_cheaper": 4,
    "targets_D_costlier": 0,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.029 [-0.047, -0.011]",
      "0.01": "-0.026 [-0.038, -0.014]",
      "0.02": "-0.092 [-0.116, -0.070]",
      "0.03": "-0.073 [-0.091, -0.057]"
    }
  },
  "D vs D-noML": {
    "comparator": "vs span program without ML bits",
    "verdict": "SUPPORTED",
    "targets_D_cheaper": 4,
    "targets_D_costlier": 0,
    "n_targets": 4,
    "by_target": {
      "0.005": "-0.132 [-0.167, -0.098]",
      "0.01": "-0.094 [-0.153, -0.033]",
      "0.02": "-0.135 [-0.162, -0.111]",
      "0.03": "-0.122 [-0.147, -0.099]"
    }
  }
}
```

## H2_fnr_at_equal_budget

```json
{
  "D vs C": {
    "verdict": "REFUTED",
    "budgets_D_lower_FNR": 1,
    "budgets_D_higher_FNR": 3,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.028 [-0.045, -0.012]",
      "0.25": "+0.043 [+0.013, +0.072]",
      "0.35": "+0.040 [+0.012, +0.067]",
      "0.5": "+0.012 [+0.003, +0.021]"
    }
  },
  "D vs C+": {
    "verdict": "REFUTED",
    "budgets_D_lower_FNR": 1,
    "budgets_D_higher_FNR": 3,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.036 [-0.055, -0.017]",
      "0.25": "+0.049 [+0.023, +0.076]",
      "0.35": "+0.054 [+0.026, +0.082]",
      "0.5": "+0.019 [+0.010, +0.030]"
    }
  },
  "D vs B2": {
    "verdict": "SUPPORTED",
    "budgets_D_lower_FNR": 4,
    "budgets_D_higher_FNR": 0,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.053 [-0.094, -0.013]",
      "0.25": "-0.084 [-0.113, -0.056]",
      "0.35": "-0.083 [-0.099, -0.068]",
      "0.5": "-0.184 [-0.224, -0.143]"
    }
  },
  "D vs D-noML": {
    "verdict": "SUPPORTED",
    "budgets_D_lower_FNR": 4,
    "budgets_D_higher_FNR": 0,
    "n_budgets": 4,
    "by_budget": {
      "0.15": "-0.130 [-0.182, -0.080]",
      "0.25": "-0.175 [-0.219, -0.136]",
      "0.35": "-0.190 [-0.225, -0.155]",
      "0.5": "-0.167 [-0.205, -0.134]"
    }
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
      "0.005": "-0.029 [-0.049, -0.007]",
      "0.01": "-0.064 [-0.081, -0.049]",
      "0.02": "-0.069 [-0.084, -0.054]",
      "0.03": "-0.135 [-0.152, -0.121]"
    }
  }
}
```
