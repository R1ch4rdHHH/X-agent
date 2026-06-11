# AI Generated Start
"""Generate ModelSpec candidates from search directive + review guidance."""

from __future__ import annotations

import re
from typing import Any

import yaml

from xagent.models.registry import apply_model_mutations, build_default_spec, get_template_meta, validate_model_spec
from xagent.models.spec import ModelSpec
from xagent.models.template_resolve import resolve_template_id


def spec_to_yaml(spec: ModelSpec) -> str:
    return yaml.safe_dump(spec.to_dict(), allow_unicode=True, sort_keys=False)


def _zoo_task_type(task_spec: dict[str, Any]) -> str:
    tt = str(task_spec.get("task_type") or "binary_classification")
    if tt == "multiclass":
        return "multiclass_classification"
    return tt


def _normalize_focus_token(s: str) -> str:
    return re.sub(r"_+", "_", str(s).lower().replace("&", "_").replace("-", "_").replace(" ", "_")).strip("_")


def _focus_requests_wide_deep(focus_l: list[str]) -> bool:
    for f in focus_l:
        nf = _normalize_focus_token(f)
        if "wide_deep" in nf or "wide_and_deep" in nf:
            return True
    return False


def _focus_requests_deeper_stack(focus_l: list[str]) -> bool:
    for f in focus_l:
        nf = _normalize_focus_token(f)
        if _focus_requests_wide_deep([nf]):
            continue
        if nf in ("deepen", "deeper", "depth", "deep_stack", "deep"):
            return True
    return False


def _mutations_from_directive(directive: Any) -> list[dict[str, Any]]:
    hp = getattr(directive, "hyperparams", None) or {}
    if isinstance(hp, dict) and hp.get("model_mutations"):
        return list(hp["model_mutations"])
    # AI Generated Start
    focus = getattr(directive, "mutation_focus", None)
    if isinstance(focus, str):
        focus_items = [focus]
    elif isinstance(focus, (list, tuple, set)):
        focus_items = [str(f) for f in focus if f is not None]
    else:
        focus_items = []
    if isinstance(hp, dict):
        fw = hp.get("framework")
        if fw:
            focus_items.append(str(fw))
    focus_l = [s.lower() for s in focus_items]
    # AI Generated End
    muts: list[dict[str, Any]] = []
    if _focus_requests_wide_deep(focus_l):
        return muts
    if any("moe" in f or "expert" in f for f in focus_l):
        muts.append(
            {
                "op": "replace_slot",
                "slot": "backbone",
                "block": "moe_tabular",
                "params": {"num_experts": 4, "expert_hidden": [64, 32], "top_k": 2},
            }
        )
    if any("res" in f or "resnet" in f for f in focus_l):
        muts.append(
            {
                "op": "stack_after",
                "slot": "backbone",
                "block": "resblock1d_stack",
                "params": {"num_blocks": 2, "width": 64},
            }
        )
    if any("widen" in f or "width" in f for f in focus_l):
        muts.append({"op": "widen", "slot": "backbone", "factor": 1.5})
    if _focus_requests_deeper_stack(focus_l):
        muts.append({"op": "deepen", "slot": "backbone", "extra_layers": 1})
    return muts


def _mutations_from_review(project_id: str) -> list[dict[str, Any]]:
    try:
        from xagent.m5_reflection.review_chat import load_review_search_guidance

        guidance = load_review_search_guidance(project_id) or {}
        return list(guidance.get("model_mutations") or [])
    except Exception:
        return []


def _primary_mutation_slot(template_id: str) -> str:
    meta = get_template_meta(template_id)
    slots = list(meta.slots) if meta else []
    if "deep" in slots:
        return "deep"
    if "representation" in slots:
        return "representation"
    if "stem" in slots:
        return "stem"
    if "backbone" in slots:
        return "backbone"
    return slots[0] if slots else "backbone"


def _variant_mutations(index: int, template_id: str) -> list[dict[str, Any]]:
    if index <= 0:
        return []
    slot = _primary_mutation_slot(template_id)
    if index == 1:
        return [{"op": "widen", "slot": slot, "factor": 1.25}]
    if index == 2:
        if slot == "deep" or slot == "backbone" or slot == "representation":
            return [{"op": "deepen", "slot": slot, "extra_layers": 1}]
        return [{"op": "widen", "slot": slot, "factor": 1.35}]
    return [{"op": "widen", "slot": slot, "factor": 1.5}]


def generate_model_specs(
    project_id: str,
    directive: Any,
    task_spec: dict[str, Any],
    *,
    input_dim: int,
    out_dim: int = 1,
    plan_mode: str = "search",
) -> list[ModelSpec]:
    """
    Build ModelSpec instances (v1 legacy path).
    Prefer generate_experiment_configs() when catalog v2 is available.
    """
    from xagent.m1_task.task_spec import normalize_task_spec_zoo_fields

    ts = normalize_task_spec_zoo_fields(dict(task_spec))
    count = max(1, int(getattr(directive, "count", None) or 1))
    template_id = resolve_template_id(ts)
    baseline = plan_mode == "baseline"
    review_muts = [] if baseline else _mutations_from_review(project_id)
    directive_muts = [] if baseline else _mutations_from_directive(directive)
    specs: list[ModelSpec] = []
    did = str(getattr(directive, "directive_id", "dir") or "dir")

    for i in range(count):
        name = f"zoo_{did}_{i}"
        spec = build_default_spec(ts, input_dim=input_dim, out_dim=out_dim, template_id=template_id, name=name)
        muts = (
            []
            if baseline
            else list(review_muts) + list(directive_muts) + _variant_mutations(i, spec.template_id)
        )
        if muts:
            spec = apply_model_mutations(spec, muts)
        errs = validate_model_spec(spec, ts)
        if errs and ts.get("modeling_paradigm") != "causal":
            pass
        specs.append(spec)
    return specs


def generate_experiment_configs(
    project_id: str,
    directive: Any,
    task_spec: dict[str, Any],
    *,
    input_dim: int,
    out_dim: int = 1,
    plan_mode: str = "search",
) -> list[Any]:
    """
    v2: ModelConfig list from catalog + directive/review overlay.
    Falls back to ModelSpec via generate_model_specs when catalog unavailable.
    """
    from xagent.models.catalog.loader import build_model_config_for_template, list_catalog_templates
    from xagent.models.compile_catalog import should_use_catalog_v2
    from xagent.models.model_config import model_config_from_directive
    from xagent.models.template_resolve import resolve_template_id

    ts = dict(task_spec)
    count = max(1, int(getattr(directive, "count", None) or 1))
    did = str(getattr(directive, "directive_id", "dir") or "dir")
    template_id = resolve_template_id(ts)
    if isinstance(getattr(directive, "model_config", None), dict) and directive.model_config.get("template_id"):
        template_id = str(directive.model_config["template_id"])

    baseline = plan_mode == "baseline"
    if baseline:
        from xagent.models.experiment_planner import build_baseline_model_config

        cfg = build_baseline_model_config(
            template_id,
            name=f"zoo_{template_id}_baseline",
            input_dim=input_dim,
            out_dim=out_dim,
            task_spec=ts,
        )
        return [cfg]

    if not should_use_catalog_v2(template_id):
        return generate_model_specs(
            project_id,
            directive,
            task_spec,
            input_dim=input_dim,
            out_dim=out_dim,
            plan_mode=plan_mode,
        )

    overlay = dict(getattr(directive, "model_config", None) or {})
    review_muts = _mutations_from_review(project_id)
    use_code = bool(getattr(directive, "coding_brief", "") or overlay.get("coding_brief"))
    if use_code and not overlay.get("use_starter"):
        overlay["use_starter"] = "llm_patch"
    configs: list[Any] = []
    for i in range(count):
        name = f"zoo_{did}_{i}"
        base = build_model_config_for_template(
            template_id,
            name=name,
            input_dim=input_dim,
            out_dim=out_dim,
            overlay=overlay,
        )
        cfg = model_config_from_directive(
            directive,
            template_id=template_id,
            name=name,
            input_dim=input_dim,
            out_dim=out_dim,
            task_spec=ts,
        )
        merged = base.model_copy(
            update={
                "name": name,
                "input": cfg.input,
                "training": {**base.training, **cfg.training},
                "causal": {**base.causal, **cfg.causal},
                "evaluation": {**base.evaluation, **cfg.evaluation},
                "coding_brief": cfg.coding_brief or base.coding_brief,
                "channel": cfg.channel if cfg.channel != "auto" else base.channel,
                "use_starter": cfg.use_starter if cfg.use_starter != "config_only" else base.use_starter,
            }
        )
        if review_muts and i == 0 and not baseline:
            merged = merged.model_copy(update={"use_starter": "llm_patch"})
        configs.append(merged)
    return configs
# AI Generated End
