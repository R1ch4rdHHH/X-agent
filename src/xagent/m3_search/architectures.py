# AI Generated Start
"""M3: generate ArchitectureDSL from SearchDirective."""

from __future__ import annotations

import json
from typing import Any, Callable

import yaml

from xagent.m2_meta.manifest import load_manifest
from xagent.m1_task.task_spec import load_task_spec
from xagent.shared.dsl_models import ArchitectureDSL
from xagent.shared.nn_output import infer_nn_output_dim
from xagent.shared.llm_coding.recipes_synth import RECIPE_ARCHITECTURE_DSL
from xagent.shared.llm_coding.service import get_llm_coding_service
from xagent.shared.llm_coding.types import SynthContext
from xagent.shared.stores import ExperimentStore
from xagent.shared.types import SearchDirective


def _template_mlp(
    input_dim: int,
    hidden: int = 64,
    name: str = "mlp_variant",
    *,
    output_dim: int = 1,
) -> ArchitectureDSL:
    return _template_mlp_stack(input_dim, [hidden], name=name, output_dim=output_dim)


def _template_mlp_stack(
    input_dim: int,
    hiddens: list[int],
    *,
    name: str = "mlp_stack",
    output_dim: int = 1,
) -> ArchitectureDSL:
    """Multi-layer MLP: Linear → BN → ReLU per hidden size, then output head."""
    if not hiddens:
        hiddens = [64]
    nodes: list[dict] = []
    edges: list[list[str]] = []
    prev_id = ""
    in_f = input_dim
    for i, h in enumerate(hiddens):
        lid = "input" if i == 0 else f"linear{i + 1}"
        bid = f"bn{i + 1}"
        rid = f"relu{i + 1}"
        nodes.extend(
            [
                {"id": lid, "params": {"type": "Linear", "params": {"in_features": in_f, "out_features": h}}},
                {"id": bid, "params": {"type": "BatchNorm1d", "params": {"num_features": h}}},
                {"id": rid, "params": {"type": "ReLU", "params": {}}},
            ]
        )
        if prev_id:
            edges.append([prev_id, lid])
        edges.extend([[lid, bid], [bid, rid]])
        prev_id = rid
        in_f = h
    nodes.append(
        {
            "id": "out",
            "params": {"type": "Linear", "params": {"in_features": in_f, "out_features": int(output_dim)}},
        }
    )
    edges.append([prev_id, "out"])
    dsl = ArchitectureDSL.model_validate({"name": name, "nodes": nodes, "edges": edges})
    dsl.validate_dag()
    return dsl


def _hidden_dims_from_directive(directive: SearchDirective) -> list[int]:
    hp = directive.hyperparams or {}
    opts = hp.get("hidden_dim_options")
    if isinstance(opts, list) and opts:
        out = [int(x) for x in opts[:4]]
        if out:
            return out
    focus = str(directive.mutation_focus or "")
    import re

    nums = [int(x) for x in re.findall(r"\b(\d{2,4})\b", focus) if 16 <= int(x) <= 1024]
    if len(nums) >= 2:
        return nums[:3]
    if nums:
        return nums[:1] + [max(32, nums[0] // 2)]
    return [128, 64, 32]


def _fallback_from_directive(
    directive: SearchDirective, input_dim: int, *, output_dim: int = 1
) -> ArchitectureDSL:
    """When LLM DSL parse fails, still honor Proposer depth/width hints."""
    hiddens = _hidden_dims_from_directive(directive)
    safe_name = "".join(c if c.isalnum() or c in "_-" else "_" for c in str(directive.action))[:48]
    return _template_mlp_stack(input_dim, hiddens, name=f"fallback_{safe_name}", output_dim=output_dim)


def _sink_node_id(dsl: ArchitectureDSL) -> str:
    outgoing = {a for a, _ in dsl.edges}
    sinks = [n.id for n in dsl.nodes if n.id not in outgoing]
    if len(sinks) == 1:
        return sinks[0]
    for n in dsl.nodes:
        if n.id == "out":
            return n.id
    return dsl.nodes[-1].id


def _ensure_output_dim(dsl: ArchitectureDSL, output_dim: int) -> ArchitectureDSL:
    """Set terminal Linear out_features to match task_type (e.g. multiclass K)."""
    if output_dim <= 0:
        return dsl
    last_id = _sink_node_id(dsl)
    data = dsl.to_yaml_dict()
    for node in data.get("nodes") or []:
        if node.get("id") != last_id:
            continue
        p = node.get("params") or {}
        if p.get("type") != "Linear":
            continue
        inner = p.get("params") or {}
        inner["out_features"] = int(output_dim)
        p["params"] = inner
    out = ArchitectureDSL.model_validate(data)
    out.validate_dag()
    return out


def _must_include_ok(dsl: ArchitectureDSL, must: list[str]) -> bool:
    if not must:
        return True
    types = {n.params.type for n in dsl.nodes}
    return any(t in types for t in must)


def generate_architectures(
    directive: SearchDirective,
    *,
    project_id: str | None = None,
    llm_fn: Callable[..., str] | None = None,
    retrieved_insights: list[dict[str, Any]] | None = None,
    last_round_summary: str = "",
    reader_hints: list[dict[str, Any]] | None = None,
) -> list[ArchitectureDSL]:
    manifest = load_manifest(project_id) if project_id else None
    input_dim = int((manifest or {}).get("nn_input_schema", {}).get("input_dim", 8))
    task_spec = load_task_spec(project_id) if project_id else {}
    output_dim = infer_nn_output_dim(task_spec or {}, project_id)
    must = (directive.constraints or {}).get("must_include") or []
    count = max(int(directive.count), 1)

    if directive.action == "generate_initial" or not directive.base_experiment:
        out = []
        for i in range(count):
            dsl = _template_mlp(
                input_dim,
                hidden=64 + i * 16,
                name=f"initial_mlp_{i}",
                output_dim=output_dim,
            )
            if _must_include_ok(dsl, must):
                out.append(dsl)
        if out:
            return out[:count]

    base_dsl_yaml = None
    if directive.base_experiment and project_id:
        store = ExperimentStore()
        df = store.get_experiments(project_id)
        row = df[df["experiment_id"] == directive.base_experiment]
        if not row.empty:
            base_dsl_yaml = row.iloc[0].get("dsl_yaml")

    prompt = {
        "directive": directive.__dict__,
        "nn_input_schema": (manifest or {}).get("nn_input_schema"),
        "base_dsl_yaml": base_dsl_yaml,
        "task_spec_summary": {
            "task_type": (task_spec or {}).get("task_type"),
            "target_column": (task_spec or {}).get("data", {}).get("target_column"),
            "nn_output_dim": output_dim,
        },
        "count": count,
        "retrieved_insights": retrieved_insights or [],
        "last_round_summary": last_round_summary or "",
        "proposal_brief": getattr(directive, "proposal_brief", "") or "",
        "reader_hints": reader_hints or [],
    }
    try:
        ctx = SynthContext(
            name="architecture_dsl",
            project_id=project_id,
            module="m3",
            label="architectures",
            payload={
                **prompt,
                "output_dim": output_dim,
                "must_include": must,
                "count": count,
            },
        )
        wrapped_llm = None
        if llm_fn is not None:
            wrapped_llm = llm_fn
        result = get_llm_coding_service().synth(
            RECIPE_ARCHITECTURE_DSL,
            ctx,
            llm_fn=wrapped_llm,
        )
        if not result.ok:
            raise ValueError(result.error or "architecture synth failed")
        parsed = result.data
        fixed: list[ArchitectureDSL] = []
        for d in parsed:
            d = _ensure_output_dim(d, output_dim)
            d.validate_dag()
            if not _must_include_ok(d, must):
                raise ValueError("must_include constraint failed")
            fixed.append(d)
        return fixed[:count]
    except Exception as exc:
        if project_id:
            from xagent.web.sessions import append_session_log

            append_session_log(
                project_id,
                f"M3 未解析 LLM 架构（{type(exc).__name__}），已按 Proposer 超参生成多层模板回退",
            )
        return [_fallback_from_directive(directive, input_dim, output_dim=output_dim) for _ in range(count)]


def dsl_to_yaml(dsl: ArchitectureDSL) -> str:
    return yaml.safe_dump(dsl.to_yaml_dict(), allow_unicode=True, sort_keys=False)
# AI Generated End
