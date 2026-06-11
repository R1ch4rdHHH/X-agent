# AI Generated Start
"""Interactive task review chat (M5b+) — user revises spec & next search plan with LLM."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Callable

from xagent.shared.llm_client import chat_completion, parse_json_response
from xagent.shared.paths import project_dir


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _session_path(project_id: str):
    return project_dir(project_id) / "review_session.json"


def _guidance_path(project_id: str):
    return project_dir(project_id) / "review_search_guidance.json"


def _empty_draft() -> dict[str, Any]:
    return {
        "task_spec_delta": {},
        "search_guidance": {},
        "model_config": {},
        "coding_brief": "",
        "model_mutations": [],
        "notes": "",
    }


def _sanitize_search_guidance(sg: dict[str, Any]) -> dict[str, Any]:
    out = dict(sg)
    hp = dict(out.get("hyperparams") or {})
    if "heads" in hp:
        hp.pop("heads", None)
        out["hyperparams"] = hp
        out.setdefault("coding_brief", "勿使用 hyperparams.heads；请改用 model_config.causal / evaluation。")
    return out


def _merge_draft(base: dict[str, Any], update: dict[str, Any] | None) -> dict[str, Any]:
    if not update:
        return base
    out = dict(base)
    if update.get("task_spec_delta") and isinstance(update["task_spec_delta"], dict):
        cur = dict(out.get("task_spec_delta") or {})
        cur.update(update["task_spec_delta"])
        out["task_spec_delta"] = cur
    if update.get("search_guidance") and isinstance(update["search_guidance"], dict):
        cur = dict(out.get("search_guidance") or {})
        cur.update(_sanitize_search_guidance(update["search_guidance"]))
        out["search_guidance"] = cur
    if update.get("model_config") and isinstance(update["model_config"], dict):
        cur = dict(out.get("model_config") or {})
        cur.update(update["model_config"])
        out["model_config"] = cur
    if update.get("coding_brief"):
        out["coding_brief"] = str(update["coding_brief"])
    if update.get("model_mutations") and isinstance(update["model_mutations"], list):
        out["model_mutations"] = list(update["model_mutations"])
    if update.get("notes"):
        out["notes"] = str(update.get("notes") or update["notes"])
    if update.get("append_summary"):
        prev = str(out.get("notes") or "")
        out["notes"] = (prev + "\n" + str(update["append_summary"])).strip()
    return out


def load_review_session(project_id: str) -> dict[str, Any] | None:
    path = _session_path(project_id)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (json.JSONDecodeError, OSError):
        return None


def save_review_session(project_id: str, session: dict[str, Any]) -> dict[str, Any]:
    session["updated_at"] = _utc_iso()
    path = _session_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(session, ensure_ascii=False, indent=2), encoding="utf-8")
    return session


def load_review_search_guidance(project_id: str) -> dict[str, Any] | None:
    path = _guidance_path(project_id)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (json.JSONDecodeError, OSError):
        return None


def ensure_review_session(
    project_id: str,
    *,
    llm_fn: Callable[..., str] | None = None,
    refresh_challenge: bool = False,
) -> dict[str, Any]:
    """Bootstrap or return review chat session; optionally refresh M5b challenge report."""
    existing = load_review_session(project_id)
    if existing and not refresh_challenge:
        return existing

    from xagent.m5_reflection.challenge import (
        challenge_report_to_dict,
        challenge_task,
        load_latest_challenge_report,
    )

    report = challenge_task(project_id, llm_fn=llm_fn) if refresh_challenge or not load_latest_challenge_report(project_id) else None
    if report is None:
        cr = load_latest_challenge_report(project_id) or {}
    else:
        cr = challenge_report_to_dict(report)

    draft = _empty_draft()
    intro = (
        "我已完成任务审查。下方是主要质疑与建议，你可以用自然语言说明要如何调整 Task Spec、"
        "评估指标、训练损失或下一轮搜索方向（架构/微参）。我会整理成可执行的修改草案。\n\n"
        "【模型库】切换结构请在草案中指定 model.template_id（如 wide_deep_v1、tab_resnet_v1）；"
        "仅写 architecture 别名也会自动映射。对话时我会根据当前任务类型列出可选模板。"
    )
    challenge_text = "\n".join(
        f"- [{c.get('severity', 'medium')}] {c.get('description', '')} → {c.get('suggestion', '')}"
        for c in (cr.get("challenges") or [])
    )
    if cr.get("proposed_spec_delta"):
        draft["task_spec_delta"] = dict(cr["proposed_spec_delta"])

    session = {
        "project_id": project_id,
        "messages": [
            {
                "role": "assistant",
                "content": f"{intro}\n\n{challenge_text}",
                "ts": _utc_iso(),
            }
        ],
        "draft": draft,
        "challenge_report": cr,
        "created_at": _utc_iso(),
    }
    if existing and existing.get("messages"):
        session["messages"] = existing["messages"]
        session["draft"] = _merge_draft(existing.get("draft") or _empty_draft(), draft)
    return save_review_session(project_id, session)


def review_chat_turn(
    project_id: str,
    user_message: str,
    *,
    llm_fn: Callable[..., str] | None = None,
) -> dict[str, Any]:
    """One user turn; returns updated session with assistant reply and merged draft."""
    msg = (user_message or "").strip()
    if not msg:
        raise ValueError("message is required")

    session = ensure_review_session(project_id, llm_fn=llm_fn)
    session["messages"].append({"role": "user", "content": msg, "ts": _utc_iso()})

    from xagent.m1_task.task_spec import load_task_spec
    from xagent.models.model_zoo_catalog import (
        build_review_model_zoo_context,
        review_model_zoo_system_instructions,
    )

    spec = load_task_spec(project_id) or {}
    zoo_catalog = build_review_model_zoo_context(spec)
    prompt = {
        "task_spec": spec,
        "model_zoo_catalog": zoo_catalog,
        "current_draft": session.get("draft") or _empty_draft(),
        "challenge_report": session.get("challenge_report"),
        "conversation": session["messages"][-12:],
        "output_schema": {
            "reply": "string (简体中文，面向用户)",
            "draft_update": {
                "task_spec_delta": (
                    "partial task_spec fields; 换模型须含 model.template_id "
                    "(见 model_zoo_catalog)，可附 model.architecture 别名"
                ),
                "search_guidance": {
                    "suggested_action": "generate_initial|mutate|finetune",
                    "mutation_focus": "string（勿用 wide_and_deep_architecture 等易误解词）",
                    "model_config": "object（v2 主路径，见 model_config.schema.md）",
                    "coding_brief": "string",
                    "hyperparams": "object（仅 lr/batch 等训练超参）",
                    "proposal_brief": "string",
                    "rationale": "string",
                    "count": "int",
                },
                "model_config": "optional top-level model_config（与 search_guidance.model_config 合并）",
                "model_mutations": (
                    "optional list, e.g. [{\"op\":\"widen\",\"slot\":\"backbone\",\"factor\":1.5}]"
                ),
                "append_summary": "optional one-line summary of changes",
            },
        },
    }
    messages = [
        {
            "role": "system",
            "content": (
                "你是 X-Agent 任务审查助手。根据实验与 Task Spec，与用户对话并迭代「修改草案」。"
                "只输出一个 JSON：reply + draft_update。draft_update 仅包含相对 current_draft 的增量。"
                "不要编造不存在的列名；修改须与 task_type 一致（multiclass 禁止 bce 训练损失）。\n"
                + review_model_zoo_system_instructions()
            ),
        },
        {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
    ]
    raw: dict[str, Any] = {}
    try:
        fn = llm_fn or (
            lambda m: chat_completion(m, project_id=project_id, module="m5b", label="review_chat")
        )
        raw = parse_json_response(fn(messages))
    except Exception:
        raw = {}

    reply = str(raw.get("reply") or "已记录你的意见；请在草案区查看建议修改，确认后可应用并继续搜索。")
    session["draft"] = _merge_draft(session.get("draft") or _empty_draft(), raw.get("draft_update"))
    session["messages"].append({"role": "assistant", "content": reply, "ts": _utc_iso()})
    save_review_session(project_id, session)
    return {
        "reply": reply,
        "draft": session["draft"],
        "messages": session["messages"],
    }


def apply_review_draft(project_id: str) -> dict[str, Any]:
    """Apply draft to task_spec + next-round search guidance file."""
    session = load_review_session(project_id) or ensure_review_session(project_id)
    draft = session.get("draft") or _empty_draft()
    applied: dict[str, Any] = {"task_spec": None, "search_guidance": False, "model_mutations": False}

    from xagent.m1_task.task_spec import revise_task_spec

    delta = draft.get("task_spec_delta") or {}
    if isinstance(delta, dict) and delta:
        applied["task_spec"] = revise_task_spec(project_id, delta, source="review_chat")
        # AI Generated Start
        try:
            from xagent.m2_meta.manifest import sync_manifest_to_task_spec

            sync_manifest_to_task_spec(project_id, applied["task_spec"])
            applied["manifest_synced"] = True
        except Exception:
            applied["manifest_synced"] = False
        # AI Generated End

    guidance = dict(draft.get("search_guidance") or {})
    model_mutations = draft.get("model_mutations")
    if isinstance(model_mutations, list) and model_mutations:
        guidance["model_mutations"] = model_mutations
        applied["model_mutations"] = True
    mc = draft.get("model_config")
    if isinstance(mc, dict) and mc:
        guidance["model_config"] = {**(guidance.get("model_config") or {}), **mc}
        applied["model_config"] = True
    if draft.get("coding_brief"):
        guidance["coding_brief"] = str(draft["coding_brief"])
    guidance = _sanitize_search_guidance(guidance)
    # Legacy: map search_guidance.hyperparams.heads → model_config.causal hint
    sg_hp = guidance.get("hyperparams") if isinstance(guidance.get("hyperparams"), dict) else {}
    if isinstance(sg_hp, dict) and sg_hp.get("heads") and "model_config" not in guidance:
        guidance.setdefault("model_config", {})
        guidance["model_config"].setdefault("coding_brief", draft.get("notes") or "")
    if isinstance(guidance, dict) and guidance:
        path = _guidance_path(project_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {**guidance, "applied_at": _utc_iso(), "source": "review_chat"}
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        applied["search_guidance"] = True

    session["last_applied_at"] = _utc_iso()
    save_review_session(project_id, session)
    return applied


def clear_review_search_guidance(project_id: str) -> None:
    path = _guidance_path(project_id)
    if path.exists():
        path.unlink()


def refresh_review_after_round(
    project_id: str,
    *,
    round_id: str,
    proposal_brief: str,
    round_summary: str,
    experiment_ids: list[str],
    is_last_round: bool,
    remaining_rounds: int | None,
) -> dict[str, Any]:
    """Append round outcome to review session (searching-phase per-round review)."""
    session = load_review_session(project_id)
    if not session:
        session = ensure_review_session(project_id, refresh_challenge=False)

    remain_txt = (
        f"自动搜索剩余 {remaining_rounds} 轮"
        if remaining_rounds is not None and remaining_rounds > 0
        else ("这是本轮批次的最后一轮" if is_last_round else "单轮搜索已完成")
    )
    ex_n = len(experiment_ids)
    body = (
        f"**第 {round_id} 轮内层搜索已完成**（{ex_n} 个实验）。\n"
        f"- 方向摘要：{proposal_brief or '—'}\n"
        f"- 轮次总结：{round_summary or '—'}\n"
        f"- {remain_txt}\n\n"
        "你可以在下方对话调整 Task Spec、训练损失、特征管线或下一轮搜索方案；"
        "确认后点击「应用草案并继续搜索」。若训练仍在进行，请等待结束后再发送消息。"
    )
    session.setdefault("messages", []).append(
        {"role": "assistant", "content": body, "ts": _utc_iso(), "kind": "round_summary"}
    )
    session["last_round"] = {
        "round_id": round_id,
        "experiment_ids": experiment_ids,
        "is_last_round": is_last_round,
        "remaining_rounds": remaining_rounds,
    }
    return save_review_session(project_id, session)
# AI Generated End
