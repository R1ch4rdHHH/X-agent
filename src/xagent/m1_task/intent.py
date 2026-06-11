# AI Generated Start
"""M1a: business intent — user choices + LLM analysis."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Callable

from xagent.m1_task.probe import load_diagnostic
from xagent.shared.llm_client import _llm_settings, chat_completion, parse_json_response
from xagent.shared.paths import project_dir

MODEL_PARADIGMS = frozenset({"discriminative", "generative", "causal"})
TASK_FAMILIES = frozenset({"classification", "regression"})


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _intent_path(project_id: str):
    return project_dir(project_id) / "business_intent.json"


def _draft_path(project_id: str):
    return project_dir(project_id) / "intent_draft.json"


def load_business_intent(project_id: str) -> dict[str, Any]:
    path = _intent_path(project_id)
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    draft = load_intent_draft(project_id)
    if draft:
        return draft
    return {}


def load_intent_draft(project_id: str) -> dict[str, Any] | None:
    path = _draft_path(project_id)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def is_intent_completed(project_id: str) -> bool:
    path = _intent_path(project_id)
    if not path.exists():
        return False
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return bool(doc.get("intent_completed"))


def save_intent_draft(project_id: str, draft: dict[str, Any]) -> dict[str, Any]:
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    draft = dict(draft)
    draft["updated_at"] = _utc_iso()
    draft.setdefault("intent_completed", False)
    _draft_path(project_id).write_text(
        json.dumps(draft, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return draft


def confirm_business_intent(project_id: str, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Persist confirmed intent; clears draft."""
    doc = dict(profile or load_intent_draft(project_id) or load_business_intent(project_id))
    if not doc.get("model_paradigm") or not doc.get("task_family"):
        raise ValueError("model_paradigm and task_family are required")
    if not str(doc.get("business_goal") or doc.get("business_goal_original") or "").strip():
        raise ValueError("business_goal is required")
    doc["intent_completed"] = True
    doc["confirmed_at"] = _utc_iso()
    doc.setdefault("business_goal", doc.get("business_goal_original", ""))
    _intent_path(project_id).write_text(
        json.dumps(doc, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    draft_path = _draft_path(project_id)
    if draft_path.exists():
        draft_path.unlink()
    return doc


def infer_task_type(
    task_family: str,
    diagnostic: dict[str, Any],
    *,
    llm_task_type: str | None = None,
) -> str:
    if task_family == "regression":
        return "regression"
    target = diagnostic.get("suggested_target")
    nunique = None
    if target:
        for col in diagnostic.get("column_stats") or []:
            if col.get("name") == target:
                nunique = col.get("nunique")
                break
    if llm_task_type in ("binary_classification", "multiclass", "regression"):
        if task_family == "classification" and llm_task_type == "regression":
            pass
        else:
            return llm_task_type
    if nunique is not None and int(nunique) <= 2:
        return "binary_classification"
    if nunique is not None and int(nunique) > 2:
        return "multiclass"
    return "binary_classification"


def analyze_business_intent(
    project_id: str,
    *,
    model_paradigm: str,
    task_family: str,
    business_goal_text: str,
    preferred_template_id: str | None = None,
    llm_fn: Callable[..., str] | None = None,
) -> dict[str, Any]:
    if model_paradigm not in MODEL_PARADIGMS:
        raise ValueError(f"invalid model_paradigm: {model_paradigm}")
    if task_family not in TASK_FAMILIES:
        raise ValueError(f"invalid task_family: {task_family}")
    goal = (business_goal_text or "").strip()
    if not goal:
        raise ValueError("business_goal_text is required")

    diagnostic = load_diagnostic(project_id) or {}
    prompt = {
        "user_selections": {
            "model_paradigm": model_paradigm,
            "task_family": task_family,
            "business_goal_text": goal,
        },
        "diagnostic_summary": {
            "row_count": diagnostic.get("row_count"),
            "suggested_target": diagnostic.get("suggested_target"),
            "target_imbalance_ratio": diagnostic.get("target_imbalance_ratio"),
            "leakage_risks": diagnostic.get("leakage_risks"),
            "high_cardinality_cols": diagnostic.get("high_cardinality_cols"),
        },
        "output_schema": {
            "intent_summary": "string (Chinese)",
            "business_goal": "string refined Chinese goal",
            "cost_matrix": {
                "false_positive": {"description": "str", "cost": "number"},
                "false_negative": {"description": "str", "cost": "number"},
            },
            "deployment": "batch|online|...",
            "constraints": ["string"],
            "suggested_task_type": "binary_classification|multiclass|regression",
            "positive_label": "optional for binary",
            "target_column": "optional override",
            "risks": ["string"],
            "confidence": "0-1",
            "rationale": "string (Chinese)",
        },
    }
    paradigm_hint = {
        "discriminative": "判别式监督学习（准确率/F1/自定义代价）",
        "generative": "生成式建模",
        "causal": "因果 uplift 建模（处理效应、Qini/AUUC；需 treatment/outcome 列）",
    }.get(model_paradigm, model_paradigm)
    messages = [
        {
            "role": "system",
            "content": (
                "你是 X-Agent 业务意图分析模块。只输出一个 JSON 对象。"
                f"用户选择的模型范式：{paradigm_hint}；任务族：{task_family}。"
                "结合业务描述与数据探针，给出精炼业务目标、代价矩阵、约束与建议 task_type。"
                "因果范式下优先建议 binary_classification 与 uplift 相关目标；"
                "全部自然语言字段用简体中文。"
            ),
        },
        {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
    ]
    raw: dict[str, Any] = {}
    if llm_fn is not None:
        try:
            raw = parse_json_response(llm_fn(messages))
        except Exception:
            raw = {}
    elif _llm_settings().get("api_key"):
        try:
            raw = parse_json_response(
                chat_completion(
                    messages,
                    project_id=project_id,
                    module="m1",
                    label="intent",
                )
            )
        except Exception:
            raw = {}

    cm = raw.get("cost_matrix") if isinstance(raw.get("cost_matrix"), dict) else {}
    fp = (cm.get("false_positive") or {}) if isinstance(cm.get("false_positive"), dict) else {}
    fn = (cm.get("false_negative") or {}) if isinstance(cm.get("false_negative"), dict) else {}
    draft = {
        "model_paradigm": model_paradigm,
        "task_family": task_family,
        "business_goal_original": goal,
        "business_goal": str(raw.get("business_goal") or goal),
        "intent_summary": str(raw.get("intent_summary") or ""),
        "cost_matrix": {
            "false_positive": {
                "description": str(fp.get("description") or "误报"),
                "cost": float(fp.get("cost", 5)),
            },
            "false_negative": {
                "description": str(fn.get("description") or "漏报"),
                "cost": float(fn.get("cost", 2000)),
            },
        },
        "deployment": str(raw.get("deployment") or "batch"),
        "constraints": list(raw.get("constraints") or []),
        "suggested_task_type": raw.get("suggested_task_type"),
        "suggested_target_column": raw.get("target_column"),
        "suggested_positive_label": raw.get("positive_label"),
        "risks": list(raw.get("risks") or []),
        "confidence": float(raw.get("confidence", 0.5)),
        "llm_rationale": str(raw.get("rationale") or ""),
        "intent_completed": False,
    }
    if model_paradigm == "causal":
        draft["modeling_paradigm"] = "causal"
        if preferred_template_id:
            draft["preferred_template_id"] = str(preferred_template_id).strip()
    return save_intent_draft(project_id, draft)
# AI Generated End
