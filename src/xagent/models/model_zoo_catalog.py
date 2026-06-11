# AI Generated Start
"""Model Zoo catalog text for review / UI prompts."""

from __future__ import annotations

from typing import Any

from xagent.models.registry import list_mutators, list_templates
from xagent.models.template_resolve import list_architecture_aliases

_MUTATOR_HINTS = {
    "replace_slot": "替换槽位积木，如 backbone / wide / deep",
    "widen": "加宽隐藏层（factor 默认 1.5）",
    "deepen": "在 MLP backbone 上多加一层（仅 mlp_* 模板）",
    "stack_after": "在某槽位后追加 ResBlock 等",
    "add_expert": "MoE 增加专家数",
    "change_topk": "MoE top_k",
    "set_head": "调整输出头维度",
}


def _zoo_task_type(task_spec: dict[str, Any]) -> str:
    tt = str(task_spec.get("task_type") or "binary_classification")
    if tt == "multiclass":
        return "multiclass_classification"
    return tt


def _zoo_paradigm(task_spec: dict[str, Any]) -> str:
    return str(task_spec.get("modeling_paradigm") or task_spec.get("model_paradigm") or "discriminative")


def build_review_model_zoo_context(task_spec: dict[str, Any]) -> dict[str, Any]:
    """Structured catalog injected into review-chat prompts."""
    paradigm = _zoo_paradigm(task_spec)
    task_type = _zoo_task_type(task_spec)
    templates = list_templates(paradigm=paradigm, task_type=task_type)
    return {
        "current_paradigm": paradigm,
        "current_task_type": task_type,
        "architecture_aliases": list_architecture_aliases(),
        "how_to_select_template": (
            "在 task_spec_delta.model 中设置 template_id（执行时以此为准）。"
            "可同时写 architecture 作为别名（如 wide_and_deep），系统会同步为 template_id。"
            "仅写 mutation_focus 含 wide/deep 字样不会切换模板。"
        ),
        "how_to_mutate": (
            "在 draft_update.model_mutations 中给出变异列表（与搜索轮次相同 schema），"
            "例如 widen/deepen/replace_slot；应用草案后会写入 review_search_guidance.json。"
        ),
        "templates": [
            {
                "template_id": t.template_id,
                "label": t.label,
                "slots": t.slots,
                "mutators": t.mutators,
                "phase": t.phase,
            }
            for t in templates
        ],
        "mutators": [
            {"mutator_id": m.mutator_id, "description": m.description, "hint": _MUTATOR_HINTS.get(m.mutator_id, "")}
            for m in list_mutators()
        ],
        "draft_examples": {
            "wide_and_deep_multiclass": {
                "task_spec_delta": {
                    "model": {
                        "template_id": "wide_deep_v1",
                        "architecture": "wide_and_deep",
                    }
                },
                "search_guidance": {
                    "mutation_focus": "wide_deep_hyperparams",
                    "proposal_brief": "采用 Wide&Deep 并调优学习率",
                },
            },
            "mlp_widen": {
                "model_mutations": [{"op": "widen", "slot": "backbone", "factor": 1.5}],
                "search_guidance": {"mutation_focus": "widen_backbone"},
            },
        },
    }


def review_model_zoo_system_instructions() -> str:
    """System-prompt appendix: model zoo selection rules for the review assistant."""
    return (
        "【Model Zoo 与架构选择】\n"
        "1) 切换模型结构：必须在 draft_update.task_spec_delta.model 中写 template_id（见用户消息里的 model_zoo_catalog.templates）。\n"
        "   可额外写 architecture 别名（见 model_zoo_catalog.architecture_aliases），与 template_id 保持一致。\n"
        "2) 禁止仅写 architecture 或 mutation_focus 含 wide/deep 却不写 template_id——那样仍会跑默认 MLP。\n"
        "3) 在 mutation_focus 中避免使用 wide_and_deep_architecture 等含 deep 子串的模糊词；"
        "   若已指定 wide_deep_v1，mutation_focus 应写 hyperparams 或 wide_deep_tuning。\n"
        "4) 结构微调（不换模板）：使用 draft_update.model_mutations，op 见 model_zoo_catalog.mutators。\n"
        "5) 向用户说明变更时，写明 template_id 与中文 label，不要只说「已改为 Wide&Deep」而不写 template_id。\n"
        "6) 多分类（multiclass）任务可选用 model_zoo_catalog.templates 中列出的全部判别式分类模板（与二分类相同列表）。"
    )
# AI Generated End
