---
name: model-zoo-catalog
description: >-
  Model Zoo v2 reference catalog: model_config, channels (fast/code), starter bundles.
  Use when selecting templates, writing review model_config, or materialize_bundle.
---

# Model Zoo Catalog (v2)

## Philosophy

- **Catalog** = reference starter + `default_config.yaml` + skills (NOT rigid ModelSpec-only IR).
- **Fast channel**: `use_starter: as_is | config_only` — no LLM.
- **Code channel**: `llm_patch | llm_rewrite` — LLM may edit `model.py` + train hook functions.

Field table: `X-agent/docs/schemas/MODEL_CODING_FIELDS.md`

## Key files

| Path | Role |
|------|------|
| `src/xagent/models/catalog/<template_id>/` | meta, starter, default_config |
| `src/xagent/models/materialize.py` | copy starter → bundle |
| `src/xagent/models/compile_catalog.py` | materialize + validate + coding |
| `src/xagent/models/model_config.py` | `ModelConfig` pydantic |

## DragonNet anti-pattern

`heads: {}` in ModelSpec is **normal**. DragonNet uses built-in `mu0/mu1/pi` in code — not per-treatment ModelSpec heads keys.

For uplift/Qini set in `model_config`:

```yaml
causal:
  treatment_column: treatment
  outcome_column: outcome
evaluation:
  uplift_score: mu1_minus_mu0
  y_true_layout: [outcome, treatment]
```

## on_exceed

Default **`reject`** — deviation over budget refuses write (no silent fallback).
