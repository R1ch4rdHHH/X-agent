# AI Generated Start
"""Unified experiment planning — baseline (round 0) and search share Model Zoo."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from xagent.models.catalog.loader import build_model_config_for_template
from xagent.models.model_config import ModelConfig
from xagent.models.template_resolve import resolve_template_id
from xagent.shared.types import SearchDirective


class PlanMode(str, Enum):
    BASELINE = "baseline"
    SEARCH = "search"


@dataclass
class BaselinePlanItem:
    name: str
    template_id: str
    baseline_entry: dict[str, Any]


def _apply_task_spec_contract(base: ModelConfig, task_spec: dict[str, Any]) -> ModelConfig:
    """Causal/evaluation fields only — no slot overrides (baseline policy)."""
    ts = task_spec or {}
    causal = dict(base.causal)
    tc = ts.get("causal") or {}
    data = ts.get("data") or {}
    if tc.get("treatment_column"):
        causal.setdefault("treatment_column", tc["treatment_column"])
    if tc.get("outcome_column"):
        causal.setdefault("outcome_column", tc["outcome_column"])
    elif data.get("target_column"):
        causal.setdefault("outcome_column", data["target_column"])
    if tc.get("treatment_values"):
        causal.setdefault("treatment_values", tc["treatment_values"])
    if tc.get("estimand"):
        causal.setdefault("estimand", tc["estimand"])
    ev = dict(base.evaluation)
    if ts.get("primary_metric"):
        ev.setdefault("primary_metric", ts["primary_metric"])
    if ts.get("evaluation") and isinstance(ts["evaluation"], dict):
        for k, v in ts["evaluation"].items():
            ev.setdefault(k, v)
    updates: dict[str, Any] = {
        "use_starter": "config_only",
        "coding_brief": "",
        "channel": "fast",
    }
    if causal:
        updates["causal"] = causal
    if ev:
        updates["evaluation"] = ev
    return base.model_copy(update=updates)


def build_baseline_model_config(
    template_id: str,
    *,
    name: str,
    input_dim: int,
    out_dim: int,
    task_spec: dict[str, Any],
) -> ModelConfig:
    """Catalog default only — no mutations, no directive/review overlay."""
    base = build_model_config_for_template(
        template_id,
        name=name,
        input_dim=input_dim,
        out_dim=out_dim,
        overlay={},
    )
    return _apply_task_spec_contract(base, task_spec)


def make_baseline_directive(*, template_id: str | None = None) -> SearchDirective:
    return SearchDirective(
        directive_id=0,
        action="establish_baseline",
        target="nn",
        count=1,
        rationale="round-0 baseline from model zoo catalog default",
        proposal_brief="基线：模型库默认配置（零变异）",
        model_config={"template_id": template_id} if template_id else {},
    )


def plan_experiment_configs(
    project_id: str,
    task_spec: dict[str, Any],
    directive: SearchDirective,
    *,
    input_dim: int,
    out_dim: int = 1,
    plan_mode: PlanMode = PlanMode.SEARCH,
    template_id: str | None = None,
) -> list[Any]:
    """
    Single entry for Zoo experiment configs.
    Baseline: catalog default, mutations blocked.
    Search: full zoo_search.generate_experiment_configs.
    """
    from xagent.models.zoo_search import generate_experiment_configs

    if plan_mode == PlanMode.BASELINE:
        tid = template_id or resolve_template_id(task_spec)
        if isinstance(directive.model_config, dict) and directive.model_config.get("template_id"):
            tid = str(directive.model_config["template_id"])
        cfg = build_baseline_model_config(
            tid,
            name=f"zoo_{tid}_baseline",
            input_dim=input_dim,
            out_dim=out_dim,
            task_spec=task_spec,
        )
        return [cfg]
    return generate_experiment_configs(
        project_id,
        directive,
        task_spec,
        input_dim=input_dim,
        out_dim=out_dim,
        plan_mode=plan_mode.value,
    )


def config_artifact_yaml(item: Any) -> str:
    import yaml

    if hasattr(item, "to_dict"):
        return yaml.safe_dump(item.to_dict(), allow_unicode=True, sort_keys=False)
    return yaml.safe_dump(dict(item), allow_unicode=True, sort_keys=False)

# AI Generated End
