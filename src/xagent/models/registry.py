# AI Generated Start
"""Model Zoo registry — templates, blocks, mutators."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from xagent.models.mutators import apply_mutations
from xagent.models.spec import ModelSpec
from xagent.models.template_resolve import resolve_template_id
from xagent.models.templates import default_spec


@dataclass
class TemplateMeta:
    template_id: str
    label: str
    paradigms: list[str]
    task_types: list[str]
    slots: list[str]
    mutators: list[str]
    phase: str = "P0"


@dataclass
class BlockMeta:
    block_id: str
    description: str


@dataclass
class MutatorMeta:
    mutator_id: str
    description: str


_CLASSIFICATION_TASK_TYPES = ["binary_classification", "multiclass_classification"]


def _classification_task_types(*extra: str) -> list[str]:
    out = list(_CLASSIFICATION_TASK_TYPES)
    for e in extra:
        if e and e not in out:
            out.append(e)
    return out


def _template_supports_task_type(meta: TemplateMeta, task_type: str) -> bool:
    if not meta.task_types:
        return True
    if task_type in meta.task_types:
        return True
    if task_type == "multiclass_classification" and "binary_classification" in meta.task_types:
        return True
    if task_type == "multiclass" and "multiclass_classification" in meta.task_types:
        return True
    return False


_TEMPLATES: list[TemplateMeta] = [
    TemplateMeta("mlp_classifier_v1", "MLP 分类器", ["discriminative"], _classification_task_types(), ["backbone"], ["replace_slot", "widen", "deepen", "add_expert"], "P0"),
    TemplateMeta("mlp_regressor_v1", "MLP 回归", ["discriminative"], ["regression"], ["backbone"], ["replace_slot", "widen", "deepen"], "P0"),
    TemplateMeta("mlp_multitask_v1", "MLP 多任务", ["discriminative"], _classification_task_types("regression"), ["backbone", "heads.*"], ["replace_slot", "set_head"], "P1"),
    TemplateMeta("tab_resnet_v1", "MLP+ResBlock1d", ["discriminative"], _classification_task_types("regression"), ["stem", "res_stack", "head"], ["replace_slot", "stack_after"], "P1"),
    TemplateMeta("wide_deep_v1", "Wide & Deep", ["discriminative"], _classification_task_types(), ["wide", "deep"], ["replace_slot"], "P1"),
    TemplateMeta("dcn_v1", "Deep & Cross（MLP 占位）", ["discriminative"], _classification_task_types("regression"), ["backbone"], ["replace_slot"], "P2"),
    TemplateMeta("dragonnet_v1", "DragonNet", ["causal"], ["binary_classification", "regression"], ["representation"], ["replace_slot", "widen", "add_expert"], "P1"),
    TemplateMeta("tarnet_v1", "TARNet", ["causal"], ["binary_classification", "regression"], ["tower_shared", "tower_t", "tower_c"], ["replace_slot", "widen"], "P1"),
    TemplateMeta("cfrnet_v1", "CFRNet", ["causal"], ["binary_classification", "regression"], ["representation"], ["replace_slot"], "P1"),
    TemplateMeta("slearner_v1", "S-Learner", ["causal"], ["binary_classification", "regression"], ["backbone"], ["replace_slot"], "P1"),
    TemplateMeta("tlearner_v1", "T-Learner", ["causal"], ["binary_classification", "regression"], ["model_0", "model_1"], ["replace_slot"], "P1"),
    TemplateMeta("vae_tabular_v1", "表格 VAE", ["generative"], ["regression", "binary_classification"], ["encoder", "decoder"], ["replace_slot", "widen"], "P2"),
    TemplateMeta("cnn_small_v1", "浅层 CNN（表格回退）", ["discriminative"], _classification_task_types(), ["backbone"], ["replace_slot"], "P1"),
    TemplateMeta("resnet18_v1", "ResNet18（表格回退）", ["discriminative"], _classification_task_types(), ["backbone"], ["replace_slot"], "P2"),
    TemplateMeta("ft_transformer_v1", "FT-Transformer（MLP 占位）", ["discriminative"], _classification_task_types("regression"), ["encoder"], ["widen", "deepen"], "P2"),
    TemplateMeta("mlp_multilabel_v1", "多标签 MLP", ["discriminative"], _classification_task_types(), ["backbone"], ["set_head"], "P2"),
    TemplateMeta("mlp_ranking_v1", "排序 MLP", ["discriminative"], ["regression"], ["backbone"], ["replace_slot"], "P2"),
]

_BLOCKS: list[BlockMeta] = [
    BlockMeta("mlp_stack", "多层 MLP"),
    BlockMeta("moe_tabular", "表格 MoE"),
    BlockMeta("resblock1d_stack", "1D ResNet 堆叠"),
    BlockMeta("linear_head", "线性输出头"),
]

_MUTATOR_LIST: list[MutatorMeta] = [
    MutatorMeta("replace_slot", "槽位替换积木"),
    MutatorMeta("widen", "加宽隐藏层"),
    MutatorMeta("deepen", "加深 MLP"),
    MutatorMeta("stack_after", "追加堆叠块"),
    MutatorMeta("add_expert", "MoE 增加专家"),
    MutatorMeta("change_topk", "MoE top_k"),
    MutatorMeta("set_head", "设置输出头维度"),
]


def list_templates(
    task_type: str | None = None,
    paradigm: str | None = None,
) -> list[TemplateMeta]:
    out = list(_TEMPLATES)
    if paradigm:
        out = [t for t in out if paradigm in t.paradigms]
    if task_type:
        if task_type == "multiclass":
            task_type = "multiclass_classification"
        out = [t for t in out if _template_supports_task_type(t, task_type)]
    return out


def list_discriminative_classification_templates() -> list[TemplateMeta]:
    """All Model Foundry templates usable for binary or multiclass classification."""
    return [
        t
        for t in _TEMPLATES
        if "discriminative" in t.paradigms and "binary_classification" in t.task_types
    ]


def list_blocks() -> list[BlockMeta]:
    return list(_BLOCKS)


def list_mutators() -> list[MutatorMeta]:
    return list(_MUTATOR_LIST)


def get_template_meta(template_id: str) -> TemplateMeta | None:
    return next((t for t in _TEMPLATES if t.template_id == template_id), None)


def build_default_spec(
    task_spec: dict[str, Any],
    *,
    input_dim: int,
    out_dim: int = 1,
    template_id: str | None = None,
    name: str | None = None,
) -> ModelSpec:
    tid = template_id or resolve_template_id(task_spec)
    return default_spec(tid, input_dim=input_dim, out_dim=out_dim, name=name)


def validate_model_spec(spec: ModelSpec, task_spec: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not spec.template_id:
        errors.append("template_id required")
    meta = next((t for t in _TEMPLATES if t.template_id == spec.template_id), None)
    if not meta:
        errors.append(f"unknown template_id: {spec.template_id}")
    paradigm = str(task_spec.get("modeling_paradigm") or "discriminative")
    if meta and paradigm not in meta.paradigms:
        errors.append(f"template {spec.template_id} incompatible with paradigm {paradigm}")
    tt = str(task_spec.get("task_type") or "")
    if tt == "multiclass":
        tt = "multiclass_classification"
    if meta and tt and not _template_supports_task_type(meta, tt):
        errors.append(f"template {spec.template_id} may not support task_type {tt}")
    if paradigm == "causal":
        causal = task_spec.get("causal") or {}
        if not causal.get("treatment_column") and not causal.get("outcome_column"):
            errors.append("causal task_spec requires causal.treatment_column and outcome_column")
    return errors


def apply_model_mutations(spec: ModelSpec, mutations: list[dict[str, Any]]) -> ModelSpec:
    valid_slots = set(spec.slots.keys()) | set(spec.heads.keys())
    filtered: list[dict[str, Any]] = []
    for m in mutations:
        slot = m.get("slot")
        if slot and str(slot) not in valid_slots:
            continue
        filtered.append(m)
    return apply_mutations(spec, filtered)


def zoo_config() -> dict[str, Any]:
    from xagent.shared.config import load_config

    return dict(load_config().get("model_zoo") or {})


def zoo_enabled() -> bool:
    return bool(zoo_config().get("enabled", True))


def prefer_zoo_over_dsl() -> bool:
    cfg = zoo_config()
    return bool(cfg.get("prefer_over_dsl", True)) and zoo_enabled()
# AI Generated End
