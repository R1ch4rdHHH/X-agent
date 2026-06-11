# AI Generated Start
"""LLM-assisted repair for generated model code (model.py only, bounded retries).

Thin wrappers around xagent.shared.llm_coding — kept for stable imports.
"""

from __future__ import annotations

from typing import Any, Callable

from xagent.m4_codegen.compile import compile_and_validate, validate_bundle, write_bundle_from_dsl
from xagent.shared.config import load_config
from xagent.shared.dsl_models import ArchitectureDSL
from xagent.shared.llm_coding.errors import CompileRepairExhausted
from xagent.shared.llm_coding.repair import (
    EDITABLE_MODEL_FILES,
    compile_and_validate_with_repair,
    llm_repair_model_py,
    repair_policy_from_config as code_repair_config_impl,
    should_use_llm_repair,
)

__all__ = [
    "CompileRepairExhausted",
    "EDITABLE_MODEL_FILES",
    "code_repair_config",
    "compile_and_validate_with_repair",
    "llm_repair_model_py",
]


def code_repair_config() -> dict[str, Any]:
    pol = code_repair_config_impl()
    cfg = load_config().get("code_repair") or {}
    return {
        "enabled": pol.enabled,
        "enabled_on_baseline": bool(cfg.get("enabled_on_baseline", True)),
        "enabled_on_search": bool(cfg.get("enabled_on_search", True)),
        "max_llm_repairs": pol.max_attempts,
        "max_stage_retries": int(cfg.get("max_stage_retries", 1)),
        "editable_files": list(pol.editable_paths),
        "train_smoke_enabled": bool(cfg.get("train_smoke_enabled", False)),
        "train_smoke_timeout_sec": int(cfg.get("train_smoke_timeout_sec", 45)),
    }


# Re-export for tests that patch validate_bundle on this module
validate_bundle = validate_bundle
write_bundle_from_dsl = write_bundle_from_dsl
compile_and_validate = compile_and_validate
# AI Generated End
