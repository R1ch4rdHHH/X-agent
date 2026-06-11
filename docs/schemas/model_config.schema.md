# model_config schema（v1）

`api_version: model_config/v1`

```yaml
api_version: model_config/v1
template_id: dragonnet_v1
channel: auto                    # auto | fast | code
use_starter: llm_patch           # as_is | config_only | llm_patch | llm_rewrite
name: zoo_9_0

input:
  dim: 3
  out_dim: 1

training:
  loss_ref: dragonnet_factual
  learning_rate: 0.001
  epochs: 5

causal:
  treatment_column: treatment
  outcome_column: outcome
  estimand: cate
  treatment_values: [0, 6]

evaluation:
  primary_metric: custom_cost
  uplift_score: mu1_minus_mu0
  y_true_layout: [outcome, treatment]

coding_brief: |
  使用 DragonNet starter；Qini 仅 t in {0,6}。

deviation:                       # 系统回填，调用方勿预填
  level: none
  files_touched: []
  lines_changed: 0
  rationale: ""
```

Python 类型：`xagent.models.model_config.ModelConfig`。
