---
name: model-zoo-modify-dragonnet
description: DragonNet catalog template — modify and validate rules.
---

# Modify DragonNet (dragonnet_v1)

## Structure

Built-in outputs: `pi`, `mu0`, `mu1` in `zoo_modules.DragonNet` — **not** ModelSpec `heads`.

## Uplift score

- Default: `mu1 - mu0` via `_uplift_score_from_out(..., "mu1_minus_mu0")`.
- Qini cost uses 2-column y_true.

## Editable train hooks

- `_batch_xy`, `_unwrap_logits`, `_uplift_score_from_out`, `_collect_eval`
- `_causal_loss` for training with treatment

## Common fixes

| Issue | Fix hook |
|-------|----------|
| Qini always 0 | `_collect_eval` + ensure treatment in batch |
| Wrong loss | `_causal_loss` / training loop in main (frozen) — use config loss_ref |

See `uplift-evaluation` skill.
