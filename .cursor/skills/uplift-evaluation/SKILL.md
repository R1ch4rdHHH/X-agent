---
name: uplift-evaluation
description: Qini / custom_cost uplift evaluation rules for X-Agent catalog bundles.
---

# Uplift Evaluation

## model_config

```yaml
causal:
  treatment_column: treatment
  outcome_column: outcome
  treatment_values: [0, 6]
evaluation:
  uplift_score: mu1_minus_mu0   # or mu1
  y_true_layout: [outcome, treatment]
```

## Data

- Batch must include `treatment` (mmoe_pt loader).
- `evaluate_task_metrics` accepts 2D y_true for Qini cost functions.

## Train

- `_collect_eval` must output uplift scores, not 0/1 labels, when `evaluation.uplift_score` set.
- DragonNet training uses `dragonnet_factual_loss` when treatment present.

## Do NOT

- Configure ModelSpec `heads["0"]` — not used by DragonNet code.
