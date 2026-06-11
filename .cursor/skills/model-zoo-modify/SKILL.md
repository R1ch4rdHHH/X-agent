---
name: model-zoo-modify
description: >-
  Rules for LLM modifying catalog bundles: model.py full, train.py whitelisted functions only.
  Use with llm_coding repair/synth on Model Zoo v2 bundles.
---

# Model Zoo Modify

## Editable scope

1. **`model.py`** — full file (AST scan + deviation line budget).
2. **`train.py`** — **only** functions listed in `editable_manifest.json` → `train_py.functions`.
3. **Never** edit `main()`, argparse, or files outside the bundle.

## Output format (repair)

Prefer JSON patch:

```json
{"old_text": "...", "new_text": "..."}
```

Or full:

```json
{"model_py": "..."}
```

Include `deviation_rationale` when changing behavior.

## Deviation limits (config `model_coding.deviation`)

| Stage | model.py lines | train hooks | max level |
|-------|----------------|-------------|-----------|
| baseline | 60 | 40 | patch |
| search | 120 | 80 | partial_train |

**on_exceed: reject** (default).

## Validate after edit

See `model-zoo-validate` skill — L0 AST → L2 dry_run → L3 task contract.
