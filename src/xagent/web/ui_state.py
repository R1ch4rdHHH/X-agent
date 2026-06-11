# AI Generated Start
"""Persist UI / long-running task state per session."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.shared.paths import project_dir
from xagent.shared.stores.experiment_store import ExperimentStore
from xagent.web.job_records import ACTIVE_STATUSES

_TASK_LABELS = {
    "advance": "推进工作流",
    "run_search": "内层搜索",
    "auto_search": "自动搜索",
    "baselining": "基线实验",
    "create_session": "创建会话",
    "round_review": "轮次审查",
}


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _state_path(project_id: str) -> Path:
    return project_dir(project_id) / "ui_state.json"


def _load(project_id: str) -> dict[str, Any]:
    path = _state_path(project_id)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _save(project_id: str, doc: dict[str, Any]) -> None:
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    doc["updated_at"] = _utc_iso()
    _state_path(project_id).write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")


_LOOP_PHASE_LABELS = {
    "queued": "搜索任务排队中，等待 Worker 领取",
    "propose": "Proposer：生成搜索方向",
    "modify": "Modifier：生成架构 DSL",
    "execute": "Executor：排队训练",
    "training": "训练子进程运行中",
    "reflect": "Reflector：提炼经验",
    "round_review": "本轮已完成，请审查并调整方向",
    "llm": "正在进行 LLM 对话",
}


def set_loop_phase(project_id: str, phase: str, label: str | None = None) -> None:
    doc = _load(project_id)
    prev_pending = dict(doc.get("pending_task") or {})
    prev_phase = str(prev_pending.get("phase") or "")
    pending = dict(prev_pending or {"type": "run_search"})
    pending["phase"] = phase
    pending["label"] = label or _LOOP_PHASE_LABELS.get(phase, phase)
    pending["experiments_active"] = _active_experiments(project_id)
    doc["pending_task"] = pending
    _save(project_id, doc)
    if prev_phase != phase:
        # AI Generated Start
        from xagent.web.sessions import append_session_log
        from xagent.web.event_store import record_action_event

        append_session_log(project_id, f"任务阶段：{pending.get('label')}")
        record_action_event(
            project_id,
            str(pending.get("type") or "task"),
            status="phase_changed",
            section=phase,
            message=str(pending.get("label") or phase),
            detail={"phase": phase},
        )
        # AI Generated End


def set_pending_task(
    project_id: str,
    task_type: str,
    *,
    label: str | None = None,
    phase: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    doc = _load(project_id)
    prev_pending = dict(doc.get("pending_task") or {})
    pending = {
        "type": task_type,
        "label": label or _TASK_LABELS.get(task_type, task_type),
        "started_at": _utc_iso(),
        **(extra or {}),
    }
    if phase is not None:
        pending["phase"] = phase
    doc["pending_task"] = pending
    _save(project_id, doc)
    # AI Generated Start
    prev_type = str(prev_pending.get("type") or "")
    if prev_type != task_type:
        from xagent.web.sessions import append_session_log
        from xagent.web.event_store import record_action_event

        append_session_log(project_id, f"任务已开始：{pending.get('label')}")
        record_action_event(
            project_id,
            task_type,
            status="started",
            section=str(phase or task_type),
            message=str(pending.get("label") or task_type),
            detail={"phase": phase},
        )
    if str(pending.get("phase") or "") == "llm":
        from xagent.web.sessions import append_session_log

        append_session_log(project_id, "正在进行 LLM 对话，请稍候…")
    # AI Generated End
    return pending


def clear_pending_task(project_id: str) -> None:
    doc = _load(project_id)
    pending = doc.get("pending_task")
    doc.pop("pending_task", None)
    _save(project_id, doc)
    if pending:
        from xagent.web.event_store import record_action_event

        record_action_event(
            project_id,
            str(pending.get("type") or "task"),
            status="succeeded",
            section=str(pending.get("phase") or "mission"),
            message=f"任务已结束：{pending.get('label') or pending.get('type')}",
        )


def _active_experiments(project_id: str) -> int:
    df = ExperimentStore().get_experiments(project_id)
    if df.empty:
        return 0
    return int(df["status"].isin(["queued", "running"]).sum())


def _age_seconds(iso_ts: str) -> float:
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - dt).total_seconds()
    except ValueError:
        return 0.0


def _reconcile_stale_create_session(project_id: str, pending: dict[str, Any]) -> bool:
    """Clear stuck wizard LLM tasks (import + redundant spec gen, hung API)."""
    from xagent.m1_task.task_spec import load_task_spec
    from xagent.shared.llm_progress import clear_llm_activity, get_llm_activity

    if str(pending.get("type") or "") != "create_session":
        return False
    started_age = _age_seconds(str(pending.get("started_at") or ""))
    activity = get_llm_activity(project_id)
    if load_task_spec(project_id) and started_age > 30:
        clear_llm_activity(project_id)
        clear_pending_task(project_id)
        return True
    if activity and str(activity.get("status") or "") == "thinking":
        idle = _age_seconds(str(activity.get("updated_at") or activity.get("started_at") or ""))
        if idle > 180:
            clear_llm_activity(project_id)
            clear_pending_task(project_id)
            return True
    elif str(pending.get("phase") or "") == "llm" and started_age > 180:
        clear_llm_activity(project_id)
        clear_pending_task(project_id)
        return True
    return False


def _baselines_finished(project_id: str) -> bool:
    from xagent.m11_workflow.engine import _baselines_done
    from xagent.m2_meta.baselines import load_plan

    plan = load_plan(project_id)
    if not plan or not plan.get("baselines"):
        return False
    return _baselines_done(project_id, plan)


def _maybe_advance_after_baselines(project_id: str) -> None:
    from xagent.m11_workflow.engine import advance_workflow, get_project_state
    from xagent.shared.types import ProjectState
    from xagent.web.sessions import append_session_log

    if get_project_state(project_id) != ProjectState.BASELINING:
        return
    if not _baselines_finished(project_id):
        return
    before = get_project_state(project_id)
    try:
        after = advance_workflow(project_id)
        if after != before:
            append_session_log(
                project_id,
                f"基线完成，工作流: {before.value} → {after.value}",
            )
    except Exception:
        pass


def reconcile_pending_task(project_id: str) -> dict[str, Any] | None:
    from xagent.web.experiment_reconcile import (
        reconcile_stale_experiments,
        reconcile_superseded_baselines,
    )

    reconcile_superseded_baselines(project_id)
    reconcile_stale_experiments(project_id)
    doc = _load(project_id)
    pending = doc.get("pending_task")
    if not pending:
        if _baselines_finished(project_id):
            _maybe_advance_after_baselines(project_id)
        return None
    if _reconcile_stale_create_session(project_id, dict(pending)):
        return None
    active = _active_experiments(project_id)
    pending = dict(pending)
    pending["experiments_active"] = active
    task_type = str(pending.get("type") or "")
    if task_type in ("baselining", "advance") and _baselines_finished(project_id):
        clear_pending_task(project_id)
        _maybe_advance_after_baselines(project_id)
        return None
    if active == 0 and task_type in ("baselining", "advance"):
        if _baselines_finished(project_id):
            clear_pending_task(project_id)
            _maybe_advance_after_baselines(project_id)
            return None
        from xagent.web.baseline_jobs import ensure_baseline_run, is_baseline_running

        if not _baselines_finished(project_id) and not is_baseline_running(project_id):
            ensure_baseline_run(project_id)
        if is_baseline_running(project_id) or _active_experiments(project_id) > 0:
            pending["phase"] = "baselining"
            doc["pending_task"] = pending
            _save(project_id, doc)
            return pending
        if _age_seconds(str(pending.get("started_at", ""))) > 15:
            clear_pending_task(project_id)
            return None
    if task_type == "round_review":
        doc["pending_task"] = pending
        _save(project_id, doc)
        return pending
    if task_type in ("auto_search", "run_search"):
        from xagent.web.job_service import get_active_job_for_project, get_job

        job_id = str(pending.get("job_id") or "")
        row = get_job(job_id, project_id=project_id) if job_id else None
        if job_id and row and str(row.get("status") or "") in ("completed", "failed", "cancelled", "lost"):
            clear_pending_task(project_id)
            return None
        if job_id and not row:
            clear_pending_task(project_id)
            return None
        if job_id and row and str(row.get("status") or "") in ACTIVE_STATUSES:
            doc["pending_task"] = pending
            _save(project_id, doc)
            return pending
        if get_active_job_for_project(project_id):
            doc["pending_task"] = pending
            _save(project_id, doc)
            return pending
        if active == 0 and _age_seconds(str(pending.get("started_at", ""))) > 120:
            clear_pending_task(project_id)
            return None
    if active == 0 and _age_seconds(str(pending.get("started_at", ""))) > 7200:
        clear_pending_task(project_id)
        return None
    doc["pending_task"] = pending
    _save(project_id, doc)
    return pending


def finish_pending_task(project_id: str) -> None:
    active = _active_experiments(project_id)
    doc = _load(project_id)
    pending = doc.get("pending_task")
    if active > 0 and pending:
        pending = dict(pending)
        pending["phase"] = "training"
        pending["experiments_active"] = active
        doc["pending_task"] = pending
        _save(project_id, doc)
        return
    if pending and str(pending.get("type")) == "baselining" and _baselines_finished(project_id):
        clear_pending_task(project_id)
        _maybe_advance_after_baselines(project_id)
        return
    clear_pending_task(project_id)


def get_pending_task(project_id: str) -> dict[str, Any] | None:
    return reconcile_pending_task(project_id)


def is_task_locked(project_id: str) -> bool:
    pending = get_pending_task(project_id)
    if not pending:
        return False
    if str(pending.get("type")) == "round_review":
        return True
    # AI Generated Start
    if str(pending.get("type")) in ("auto_search", "run_search"):
        from xagent.runtime.project_runtime import pending_job_is_active

        if pending.get("job_id") and not pending_job_is_active(project_id, pending):
            clear_pending_task(project_id)
            return False
        if pending.get("job_id"):
            return True
    # AI Generated End
    if str(pending.get("type")) in ("baselining", "advance") and str(pending.get("phase")) == "baselining":
        from xagent.web.baseline_jobs import is_baseline_running

        if _baselines_finished(project_id):
            return False
        active = _active_experiments(project_id)
        if not is_baseline_running(project_id) and active == 0 and not _baselines_finished(project_id):
            return False
    return True


def get_ui_state(project_id: str) -> dict[str, Any]:
    doc = _load(project_id)
    pending = reconcile_pending_task(project_id)
    return {
        "pending_task": pending,
        "last_actions": doc.get("last_actions") or [],
        "round_review": doc.get("round_review"),
    }


def record_action(project_id: str, action: str, *, detail: str = "") -> None:
    doc = _load(project_id)
    actions = list(doc.get("last_actions") or [])
    actions.insert(0, {"action": action, "detail": detail, "at": _utc_iso()})
    doc["last_actions"] = actions[:20]
    _save(project_id, doc)
# AI Generated End
