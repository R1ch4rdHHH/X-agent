# AI Generated Start
"""Model zoo (templates, blocks, registry) — see docs/development/MODEL_ZOO_PLAN.md."""

from xagent.models.compile_bundle import compile_model_spec, compile_model_spec_with_repair
from xagent.models.registry import (
    apply_model_mutations,
    build_default_spec,
    list_blocks,
    list_mutators,
    list_templates,
    prefer_zoo_over_dsl,
    validate_model_spec,
    zoo_enabled,
)
from xagent.models.spec import ModelSpec
from xagent.models.template_resolve import list_template_defaults, resolve_template_id
from xagent.models.zoo_search import generate_model_specs, spec_to_yaml

__all__ = [
    "ModelSpec",
    "apply_model_mutations",
    "build_default_spec",
    "compile_model_spec",
    "compile_model_spec_with_repair",
    "generate_model_specs",
    "list_blocks",
    "list_mutators",
    "list_template_defaults",
    "list_templates",
    "prefer_zoo_over_dsl",
    "resolve_template_id",
    "spec_to_yaml",
    "validate_model_spec",
    "zoo_enabled",
]
# AI Generated End
