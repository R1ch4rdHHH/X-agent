---
name: llmcoding
description: >-
  X-Agent unified LLM coding layer (synth + bounded repair). Use when adding or
  changing LLM-generated artifacts (model.py, dataset contract, ArchitectureDSL,
  task_spec/manifest JSON), code_repair, or xagent.shared.llm_coding.
---

# X-Agent LLM Coding

## Architecture

Two pipelines only — do not add open-ended ReAct agents to production paths.

| Pipeline | Entry | Use for |
|----------|--------|---------|
| **Synth** | `LlmCodingService.synth(recipe, ctx)` | One-shot structured output (JSON/YAML/code) |
| **Repair** | `repair_until_valid` / `compile_and_validate_with_repair` | Verifier fails → bounded `model.py` fixes |

Package: `xagent/shared/llm_coding/`

| Module | Role |
|--------|------|
| `service.py` | Facade `LlmCodingService`, `get_llm_coding_service()` |
| `invoke.py` | Wraps `chat_completion` (+ optional `llm_fn` inject) |
| `recipes_synth.py` | `SynthRecipe` registry + builders |
| `repair.py` | `RepairRecipe`, `model_py_repair_recipe`, `compile_and_validate_with_repair` |
| `guard.py` | `ArtifactGuard`: editable whitelist, `ast_scan`, rollback |
| `verifiers.py` | `BundleCompileVerifier`, `ZooBundleVerifier` |
| `errors.py` | `CompileRepairExhausted` |

Legacy imports: `xagent.m4_codegen.code_repair` re-exports repair APIs.

## Adding a new Synth recipe

1. Define `SynthRecipe` in `recipes_synth.py` (or colocate if module-specific).
2. Register in `get_synth_recipe()`.
3. Call from feature code:

```python
from xagent.shared.llm_coding.service import get_llm_coding_service
from xagent.shared.llm_coding.types import SynthContext

ctx = SynthContext(name="my_recipe", project_id=pid, payload={...})
result = get_llm_coding_service().synth("my_recipe", ctx, llm_fn=llm_fn)
if not result.ok:
    ...  # fallback
data = result.data
```

4. Put **deterministic** merge/write logic in the caller or `materialize` — not in the LLM prompt alone.

## Adding repair for a new artifact

1. Extend `editable_paths` in config `code_repair.editable_files` only if security-reviewed.
2. Add `Verifier` in `verifiers.py` if validation differs from `validate_bundle`.
3. Reuse `model_py_repair_recipe(verifiers=[...])` for PyTorch bundles.

**Baseline worker** must not enable LLM repair (`code_repair.enabled` or caller skips repair).

## Config

`code_repair` in `config.yaml` (see `config.yaml.example`):

- `enabled` — master switch
- `enabled_on_baseline` — default `false` (production)
- `enabled_on_search` — default `true` (M6 / Model Zoo)
- `max_llm_repairs`, `max_stage_retries`, `editable_files`
- `train_smoke_enabled`, `train_smoke_timeout_sec`

Use `should_use_llm_repair(baseline=True|False)` from `xagent.m4_codegen.code_repair`.

## Context limits

`clip.py`: `ERROR_CLIP=8000`, `SOURCE_CLIP=12000` for repair prompts.

## Tests

- `tests/unit/test_llm_coding.py`
- `tests/unit/test_code_repair.py` (patches `m4_codegen.compile.validate_bundle`)

Inject `llm_fn(messages) -> str` for unit tests; signature is **messages list**, not raw prompt dict.

## Do not

- Route M6/M11 workflow through open tool loops.
- Write `train.py` or paths outside bundle via LLM without review.
- Import smolagents / mini-coding-agent into production modules.
