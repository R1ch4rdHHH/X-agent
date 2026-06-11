# AI Generated Start
"""Stable UI contracts for mission status, section progress, and actions."""

from __future__ import annotations

import uuid
from typing import Any

from xagent.shared.json_util import sanitize_for_json
from xagent.shared.types import ProjectState


SECTION_DEFS: list[tuple[str, str, str]] = [
    ("launch", "Launch", "init"),
    ("intent", "Business Intent", "awaiting_intent"),
    ("task_spec", "Task Spec", "task_define"),
    ("manifest", "Manifest", "manifest_ready"),
    ("baselines", "Baselines", "baselining"),
    ("search", "Agent Search", "searching"),
    ("review", "Review", "task_review"),
    ("final_eval", "Final Eval", "final_eval"),
    ("completed", "Completed", "completed"),
]

PHASE_SECTION = {
    "llm": "intent",
    "manifest": "manifest",
    "baselining": "baselines",
    "propose": "search",
    "modify": "search",
    "execute": "search",
    "training": "search",
    "reflect": "search",
    "round_review": "review",
}

WORKFLOW_INDEX = {state: i for i, (_, _, state) in enumerate(SECTION_DEFS)}


def _workflow_state(detail: dict[str, Any]) -> str:
    return str(detail.get("workflow_state") or detail.get("progress", {}).get("workflow", {}).get("state") or "init")


def _pending(detail: dict[str, Any]) -> dict[str, Any] | None:
    return detail.get("pending_task") or detail.get("progress", {}).get("pending_task") or detail.get("ui_state", {}).get("pending_task")


def _experiments(detail: dict[str, Any]) -> dict[str, Any]:
    return detail.get("progress", {}).get("experiments") or {}


def build_mission_status(detail: dict[str, Any]) -> dict[str, Any]:
    wf = _workflow_state(detail)
    pending = _pending(detail)
    exp = _experiments(detail)
    active = int(exp.get("active") or detail.get("experiments_active") or 0)
    if detail.get("category") == "completed" or wf == ProjectState.COMPLETED.value:
        state = "completed"
    elif pending:
        state = "running"
    elif wf == ProjectState.TASK_REVIEW.value:
        state = "review_needed"
    elif active > 0:
        state = "running"
    elif str(wf).startswith("failed"):
        state = "failed"
    else:
        state = "idle"
    return sanitize_for_json(
        {
            "project_id": detail.get("session_id") or detail.get("project_id"),
            "display_name": detail.get("display_name"),
            "workflow_state": wf,
            "state": state,
            "active_experiments": active,
            "pending_task": pending,
            "best_primary_score": detail.get("best_primary_score")
            or detail.get("progress", {}).get("search", {}).get("best_primary_score"),
            "budget_used": detail.get("budget_used") or detail.get("progress", {}).get("search", {}).get("budget_used"),
            "budget_total": detail.get("budget_total") or detail.get("progress", {}).get("search", {}).get("budget_total"),
        }
    )


def build_sections(detail: dict[str, Any]) -> list[dict[str, Any]]:
    wf = _workflow_state(detail)
    pending = _pending(detail) or {}
    phase = str(pending.get("phase") or "")
    current_section = PHASE_SECTION.get(phase)
    wf_idx = WORKFLOW_INDEX.get(wf, 0)
    baselines = detail.get("progress", {}).get("baselines") or detail.get("baselines") or {}
    search = detail.get("progress", {}).get("search") or {}
    exp = _experiments(detail)
    round_count = len(detail.get("search_rounds") or [])
    out: list[dict[str, Any]] = []
    for idx, (sid, label, state_name) in enumerate(SECTION_DEFS):
        status = "pending"
        if idx < wf_idx:
            status = "done"
        if idx == wf_idx or sid == current_section:
            status = "running" if pending or exp.get("active") else "current"
        if sid == "review" and wf == ProjectState.TASK_REVIEW.value:
            status = "blocked"
        if sid == "completed" and wf == ProjectState.COMPLETED.value:
            status = "done"
        progress_pct: int | None = None
        message = ""
        iteration = {"current": 0, "total": 0}
        if sid == "manifest":
            has_manifest = bool(detail.get("has_manifest")) or bool(detail.get("manifest"))
            if has_manifest:
                message = "Manifest 已生成"
                progress_pct = 100
            else:
                message = "等待生成 Manifest"
                progress_pct = None
        elif sid == "baselines":
            total = int(baselines.get("total") or 0)
            done = int(baselines.get("done") or 0)
            progress_pct = int(100 * done / total) if total else None
            iteration = {"current": done, "total": total}
            message = f"基线 {done}/{total}" if total else "等待启动基线"
        elif sid == "search":
            total = int(search.get("budget_total") or detail.get("budget_total") or 0)
            used = int(search.get("budget_used") or detail.get("budget_used") or 0)
            progress_pct = int(100 * used / total) if total else None
            iteration = {"current": used or round_count, "total": total}
            message = f"预算 {used}/{total}" if total else f"轮次 {round_count}"
        elif sid == current_section and pending:
            progress_pct = pending.get("progress_pct")
            message = str(pending.get("label") or pending.get("phase") or "")
        out.append(
            sanitize_for_json(
                {
                    "id": sid,
                    "label": label,
                    "workflow_state": state_name,
                    "status": status,
                    "progress_pct": progress_pct,
                    "message": message,
                    "iteration": iteration,
                    "phase": phase if sid == current_section else "",
                }
            )
        )
    return out


def build_actions(detail: dict[str, Any]) -> dict[str, Any]:
    wf = _workflow_state(detail)
    pending = _pending(detail)
    # AI Generated Start
    active_job = detail.get("active_job") or {}
    job_active = str(active_job.get("status") or "") in {"queued", "running", "retrying", "cancelling"}
    locked = bool(pending) or job_active
    # AI Generated End
    terminal = detail.get("category") == "completed" or wf == ProjectState.COMPLETED.value
    task_review = wf == ProjectState.TASK_REVIEW.value
    can_advance = wf in (
        ProjectState.TASK_DEFINE.value,
        ProjectState.MANIFEST_READY.value,
        ProjectState.TASK_REVISE.value,
        ProjectState.BASELINING.value,
        ProjectState.FINAL_EVAL.value,
    ) and not locked and not terminal
    ui_state = detail.get("ui_state") or {}
    review = detail.get("review") or {}
    round_review = ui_state.get("round_review") or {}
    round_waiting = bool(
        review.get("round_review_waiting")
        or round_review.get("waiting")
        or pending and pending.get("type") == "round_review"
    )
    review_required = task_review or round_waiting
    search_blocked_reason = None
    if review_required:
        search_blocked_reason = (
            "请先在 Review 完成审查确认，再回到 Overview 运行搜索"
            if task_review
            else "请先在 Review 完成本轮审查确认，再回到 Overview 运行搜索"
        )
    can_search = (
        wf in (ProjectState.SEARCHING.value, ProjectState.OPTIMIZING.value)
        and not locked
        and not terminal
        and not review_required
    )
    primary = {"id": "idle", "label": "等待操作", "enabled": False, "target_tab": "overview"}
    if task_review:
        primary = {"id": "review", "label": "前往 Review 确认审查", "enabled": True, "target_tab": "review", "command": None}
    elif round_waiting:
        primary = {"id": "review", "label": "请先完成审查确认", "enabled": True, "target_tab": "review", "command": None}
    elif locked:
        # AI Generated Start
        label = str((pending or {}).get("label") or active_job.get("label") or "任务进行中")
        primary = {
            "id": "wait",
            "label": label,
            "enabled": False,
            "target_tab": "logs",
            "command": None,
        }
        # AI Generated End
    elif can_search:
        primary = {"id": "run_search", "label": "运行下一轮搜索", "enabled": True, "target_tab": "experiments", "command": "run_search"}
    elif can_advance and wf == ProjectState.TASK_DEFINE.value:
        primary = {"id": "advance", "label": "生成 Manifest", "enabled": True, "target_tab": "artifacts", "command": "advance"}
    elif can_advance and wf == ProjectState.MANIFEST_READY.value:
        primary = {"id": "advance", "label": "启动基线实验", "enabled": True, "target_tab": "overview", "command": "advance"}
    elif wf == ProjectState.BASELINING.value:
        bl = detail.get("progress", {}).get("baselines") or detail.get("baselines") or {}
        total = int(bl.get("total") or 0)
        done = int(bl.get("done") or 0)
        items = bl.get("items") or []
        has_failed = any(str(it.get("status") or "").startswith("failed") for it in items)
        if total > 0 and done >= total:
            primary = {
                "id": "advance",
                "label": "基线完成后推进",
                "enabled": not locked,
                "target_tab": "overview",
                "command": "advance",
            }
        elif total > 0 and has_failed and not locked:
            primary = {
                "id": "retry_baselines",
                "label": "重试基线实验",
                "enabled": True,
                "target_tab": "logs",
                "command": "retry_baselines",
            }
        elif can_advance:
            primary = {
                "id": "advance",
                "label": "基线完成后推进",
                "enabled": True,
                "target_tab": "overview",
                "command": "advance",
            }
    elif can_advance:
        primary = {"id": "advance", "label": "推进工作流", "enabled": True, "target_tab": "overview", "command": "advance"}
    elif terminal:
        primary = {"id": "summary", "label": "查看总结", "enabled": True, "target_tab": "artifacts", "command": None}
    return sanitize_for_json(
        {
            "locked": locked,
            "primary": primary,
            "active_job": active_job,
            "can_advance": can_advance,
            "can_run_search": can_search,
            "can_auto_search": can_search,
            "can_review": wf in (ProjectState.TASK_REVIEW.value, ProjectState.SEARCHING.value, ProjectState.OPTIMIZING.value),
            "can_finish_search": can_search,
            "search_blocked_reason": search_blocked_reason,
            "review_required": review_required,
        }
    )


def build_attention_queue(detail: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    wf = _workflow_state(detail)
    pending = _pending(detail)
    if wf == ProjectState.TASK_REVIEW.value or (pending and pending.get("type") == "round_review"):
        items.append(
            {
                "kind": "review",
                "severity": "warning",
                "message": "当前任务等待审查确认",
                "target_tab": "review",
            }
        )
    progress = detail.get("progress", {})
    failed_map = progress.get("search", {}).get("failed_experiments") or {}
    failed = sum(int(v) for v in failed_map.values()) if isinstance(failed_map, dict) else 0
    if int(failed or 0) > 0:
        items.append(
            {
                "kind": "failed_experiments",
                "severity": "error",
                "message": f"{failed} 个实验失败，请查看诊断与日志",
                "target_tab": "experiments",
            }
        )
    if detail.get("intent_required"):
        items.append(
            {
                "kind": "intent_required",
                "severity": "info",
                "message": "需要完成业务意图向导",
                "target_tab": "overview",
            }
        )
    return sanitize_for_json(items)


def build_action_result(
    project_id: str,
    action: str,
    *,
    status: str = "accepted",
    job_id: str | None = None,
    visible_message: str = "",
    section_progress: dict[str, Any] | None = None,
    next_poll_after_ms: int = 1200,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return sanitize_for_json(
        {
            "project_id": project_id,
            "action_id": str(uuid.uuid4()),
            "action": action,
            "status": status,
            "job_id": job_id,
            "visible_message": visible_message or action,
            "section_progress": section_progress or {},
            "next_poll_after_ms": next_poll_after_ms,
            **(extra or {}),
        }
    )


# AI Generated End
