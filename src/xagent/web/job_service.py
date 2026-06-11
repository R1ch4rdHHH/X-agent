# AI Generated Start
"""Job service facade for agent-loop jobs."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from xagent.runtime.locks import ProjectLockError, project_lock
from xagent.shared.config import load_config
from xagent.shared.paths import project_dir
from xagent.shared.time_util import utc_iso
from xagent.web import background_jobs
from xagent.web.event_store import record_action_event
from xagent.web.job_records import (
    ACTIVE_STATUSES,
    TERMINAL_STATUSES,
    get_active_job_record,
    mark_job_lost,
    read_job_record,
    update_job_record,
    write_job_record,
)
from xagent.web.ui_state import set_pending_task


def _age_seconds(ts: str | None) -> float:
    if not ts:
        return 0.0
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds())
    except ValueError:
        return 0.0


def _queue_config() -> dict[str, Any]:
    queue = (load_config().get("queue") or {})
    return {
        "backend": str(queue.get("backend") or "inprocess"),
        "fallback_inprocess": bool(queue.get("fallback_inprocess", False)),
    }


def _celery_enabled() -> bool:
    return _queue_config()["backend"] == "celery"


def _celery_status(state: str) -> str:
    return {
        "PENDING": "queued",
        "RECEIVED": "queued",
        "STARTED": "running",
        "RETRY": "retrying",
        "SUCCESS": "completed",
        "FAILURE": "failed",
        "REVOKED": "cancelled",
    }.get(str(state or "").upper(), str(state or "unknown").lower())


def _status_after_cancel(celery_state: str) -> str:
    if celery_state in ("PENDING", "REVOKED"):
        return "cancelled"
    if celery_state in ("STARTED", "RETRY"):
        return "cancelling"
    return _celery_status(celery_state)


def _sync_celery_job_row(row: dict[str, Any], job_id: str) -> dict[str, Any]:
    project_id = str(row["project_id"])
    stored = str(row.get("status") or "")
    if stored in TERMINAL_STATUSES:
        return row
    result = _async_result(str(row["celery_task_id"]))
    celery_state = str(result.state or "")
    patch: dict[str, Any] = {"celery_state": celery_state}
    if stored == "cancelling":
        patch["status"] = _status_after_cancel(celery_state)
        if patch["status"] == "cancelled":
            patch.setdefault("cancelled_at", utc_iso())
    elif stored == "queued" and celery_state == "PENDING":
        age = _age_seconds(str(row.get("created_at") or row.get("updated_at") or ""))
        cancel_at = row.get("cancel_requested_at")
        cancel_age = _age_seconds(str(cancel_at)) if cancel_at else 0.0
        if cancel_age > 0:
            patch["status"] = "cancelled"
            patch["cancelled_at"] = row.get("cancelled_at") or utc_iso()
        elif age > 900:
            return mark_job_lost(project_id, job_id, "Celery 任务长时间停留在 PENDING，可能 Worker 未启动")
    else:
        patch["status"] = _celery_status(celery_state)
    if result.failed():
        patch["error"] = str(result.result)
    if result.successful() and isinstance(result.result, dict):
        patch.update(result.result)
    return update_job_record(project_id, job_id, **patch)


def _async_result(celery_task_id: str):
    from celery.result import AsyncResult
    from xagent.worker.celery_app import celery_app

    return AsyncResult(celery_task_id, app=celery_app)


def _revoke_celery_task(celery_task_id: str) -> None:
    from xagent.worker.celery_app import celery_app

    celery_app.control.revoke(celery_task_id, terminate=True)


STALE_CELERY_PENDING_SEC = 90
_FORCE_INPROCESS_ERROR_MARKERS = ("unknown slot: backbone",)


def _should_force_inprocess_after_failures(project_id: str) -> str | None:
    """Use in-process runner when recent Celery jobs failed with known stale-worker errors."""
    from xagent.web.job_records import list_job_records

    for row in list_job_records(project_id)[:8]:
        if str(row.get("status") or "") != "failed":
            continue
        if row.get("backend") != "celery":
            continue
        err = str(row.get("error") or "")
        for marker in _FORCE_INPROCESS_ERROR_MARKERS:
            if marker in err:
                return err
    return None


def celery_workers_online(*, timeout_sec: float = 2.0) -> bool:
    """True when at least one Celery worker responds to inspect ping."""
    if not _celery_enabled():
        return False
    try:
        from xagent.worker.celery_app import celery_app

        ping = celery_app.control.inspect(timeout=timeout_sec).ping() or {}
        return bool(ping)
    except Exception:
        return False


def _queue_health_uncached() -> dict[str, Any]:
    backend = _queue_config()["backend"]
    return {
        "backend": backend,
        "fallback_inprocess": _queue_config()["fallback_inprocess"],
        "worker_online": celery_workers_online() if backend == "celery" else None,
        "stale_pending_sec": STALE_CELERY_PENDING_SEC,
    }


def queue_health(*, force: bool = False) -> dict[str, Any]:
    if force:
        return _queue_health_uncached()
    from xagent.web.read_cache import cached_get

    from xagent.shared.config import load_config

    ttl = float((load_config().get("web") or {}).get("queue_health_cache_sec") or 30.0)
    return cached_get("queue_health", ttl, _queue_health_uncached)


def _pending_label(task_type: str, max_rounds: int) -> str:
    if task_type == "run_search":
        return "单轮搜索排队中…"
    return f"自动搜索排队中（最多 {max_rounds} 轮）…"


def _start_inprocess(project_id: str, *, max_rounds: int) -> str:
    job_id = background_jobs.start_agent_loop_run(project_id, max_rounds=max_rounds)
    row = read_job_record(project_id, job_id)
    if row and str(row.get("status") or "") in ACTIVE_STATUSES:
        update_job_record(project_id, job_id, backend="inprocess")
    return job_id


def reconcile_orphan_inprocess_job(project_id: str, row: dict[str, Any]) -> dict[str, Any]:
    """Close in-process jobs left queued on disk after the worker thread finished or the server restarted."""
    if row.get("backend") != "inprocess":
        return row
    if str(row.get("status") or "") not in ACTIVE_STATUSES:
        return row
    job_id = str(row.get("job_id") or "")
    with background_jobs._jobs_lock:
        mem = dict(background_jobs._jobs.get(job_id) or {})
    if mem and str(mem.get("status") or "") in ACTIVE_STATUSES:
        return row
    age = _age_seconds(str(row.get("created_at") or row.get("updated_at") or ""))
    if age < 45:
        return row
    from xagent.web.ui_state import _load as _load_ui_state

    pending = (_load_ui_state(project_id) or {}).get("pending_task") or {}
    if pending and str(pending.get("job_id") or "") == job_id:
        return row
    rounds_path = project_dir(project_id) / "search_rounds.jsonl"
    if rounds_path.exists():
        created = str(row.get("created_at") or "")
        for line in rounds_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            finished = str(rec.get("finished_at") or "")
            if finished and (not created or finished >= created):
                return update_job_record(
                    project_id,
                    job_id,
                    status="completed",
                    note="进程内任务已结束（孤儿记录已对齐）",
                )
    if age > 120:
        return update_job_record(
            project_id,
            job_id,
            status="completed",
            note="进程内任务超时无活跃线程（孤儿记录已关闭）",
        )
    return row


def maybe_rescue_stale_celery_job(project_id: str, job_id: str) -> str | None:
    """Fall back to in-process execution when Celery never picks up the task."""
    if not _queue_config()["fallback_inprocess"]:
        return None
    row = read_job_record(project_id, job_id)
    if not row or row.get("backend") != "celery":
        return None
    row = _sync_celery_job_row(row, job_id)
    if str(row.get("status") or "") in TERMINAL_STATUSES:
        return None
    if str(row.get("celery_state") or "") != "PENDING" or str(row.get("status") or "") != "queued":
        return None
    age = _age_seconds(str(row.get("created_at") or ""))
    if age < STALE_CELERY_PENDING_SEC:
        return None
    celery_id = row.get("celery_task_id")
    if celery_id:
        try:
            _revoke_celery_task(str(celery_id))
        except Exception:
            pass
    update_job_record(
        project_id,
        job_id,
        status="lost",
        error="Celery Worker 未领取任务，已回退进程内执行",
    )
    record_action_event(
        project_id,
        str(row.get("task_type") or "run_search"),
        status="lost",
        section="search",
        message="Celery 排队超时，已回退进程内执行",
        detail={"job_id": job_id, "age_sec": int(age)},
    )
    max_rounds = int(row.get("max_rounds") or 1)
    task_type = str(row.get("task_type") or ("run_search" if max_rounds == 1 else "auto_search"))
    new_id = _start_inprocess(project_id, max_rounds=max_rounds)
    set_pending_task(
        project_id,
        task_type,
        phase="queued",
        label="进程内搜索启动中…",
        extra={"job_id": new_id},
    )
    record_action_event(
        project_id,
        task_type,
        status="queued",
        section="search",
        message="已切换为进程内搜索",
        detail={"job_id": new_id, "replaced_job_id": job_id},
    )
    return new_id


def start_agent_loop_run(project_id: str, *, max_rounds: int = 5) -> str:
    # AI Generated Start
    try:
        with project_lock(project_id):
            active = get_active_job_record(project_id)
            if active:
                reconciled = get_job(str(active["job_id"]), project_id=project_id) or active
                if str(reconciled.get("status") or "") in ACTIVE_STATUSES:
                    return str(active["job_id"])

            cfg = _queue_config()
            job_id = str(uuid.uuid4())
            task_type = "run_search" if max_rounds == 1 else "auto_search"
            label = "单轮搜索" if max_rounds == 1 else f"自动搜索（最多 {max_rounds} 轮）"
            force_reason = _should_force_inprocess_after_failures(project_id) if cfg["fallback_inprocess"] else None
            if not _celery_enabled() or force_reason:
                job_id = _start_inprocess(project_id, max_rounds=max_rounds)
                set_pending_task(
                    project_id,
                    task_type,
                    phase="queued",
                    label="进程内搜索启动中…" if force_reason else _pending_label(task_type, max_rounds),
                    extra={"job_id": job_id},
                )
                if force_reason:
                    record_action_event(
                        project_id,
                        task_type,
                        status="queued",
                        section="search",
                        message="检测到 Celery Worker 旧版本错误，已改用进程内执行",
                        detail={"job_id": job_id, "reason": force_reason},
                    )
            elif cfg["fallback_inprocess"] and not celery_workers_online():
                job_id = _start_inprocess(project_id, max_rounds=max_rounds)
                set_pending_task(
                    project_id,
                    task_type,
                    phase="queued",
                    label="进程内搜索启动中…",
                    extra={"job_id": job_id},
                )
                record_action_event(
                    project_id,
                    task_type,
                    status="queued",
                    section="search",
                    message="未检测到 Celery Worker，已直接使用进程内执行",
                    detail={"job_id": job_id, "reason": "no_worker"},
                )
            else:
                row = write_job_record(
                    {
                        "job_id": job_id,
                        "project_id": project_id,
                        "status": "queued",
                        "rounds": [],
                        "max_rounds": max_rounds,
                        "backend": "celery",
                        "task_type": task_type,
                    }
                )
                set_pending_task(
                    project_id,
                    task_type,
                    phase="queued",
                    label=_pending_label(task_type, max_rounds),
                    extra={"job_id": job_id},
                )
                try:
                    from xagent.worker.tasks import run_agent_loop_task

                    result = run_agent_loop_task.apply_async(args=[project_id, max_rounds, job_id])
                    write_job_record({**row, "celery_task_id": result.id, "status": "queued"})
                except Exception as exc:
                    update_job_record(project_id, job_id, status="failed", error=str(exc))
                    record_action_event(
                        project_id,
                        task_type,
                        status="failed",
                        section="search",
                        message=f"Celery 提交失败：{exc}",
                        detail={"job_id": job_id},
                    )
                    if not cfg["fallback_inprocess"]:
                        raise
                    job_id = _start_inprocess(project_id, max_rounds=max_rounds)
                    set_pending_task(
                        project_id,
                        task_type,
                        phase="queued",
                        label="进程内搜索启动中…",
                        extra={"job_id": job_id},
                    )
                    record_action_event(
                        project_id,
                        task_type,
                        status="queued",
                        section="search",
                        message="Celery 不可用，已回退到进程内执行",
                        detail={"job_id": job_id},
                    )
    except ProjectLockError:
        active = get_active_job_record(project_id)
        if active:
            reconciled = get_job(str(active["job_id"]), project_id=project_id) or active
            if str(reconciled.get("status") or "") in ACTIVE_STATUSES:
                return str(active["job_id"])
        raise
    # AI Generated End
    record_action_event(
        project_id,
        "run_search" if max_rounds == 1 else "auto_search",
        status="queued",
        section="search",
        message=f"{'单轮搜索' if max_rounds == 1 else '自动搜索'}已排队（最多 {max_rounds} 轮）",
        detail={"job_id": job_id, "max_rounds": max_rounds},
    )
    return job_id


def get_job(job_id: str, *, project_id: str | None = None) -> dict[str, Any] | None:
    row = None
    if project_id:
        row = read_job_record(project_id, job_id)
    if not row:
        row = background_jobs.get_job(job_id, project_id=project_id)
    if not row:
        return None
    if row.get("backend") != "celery" or not row.get("celery_task_id"):
        return row
    if str(row.get("status") or "") in TERMINAL_STATUSES:
        return row
    try:
        row = _sync_celery_job_row(row, job_id)
    except Exception as exc:
        if str(row.get("status") or "") in ACTIVE_STATUSES and _celery_enabled():
            row = mark_job_lost(str(row["project_id"]), job_id, f"Celery result unavailable: {exc}")
            record_action_event(
                str(row["project_id"]),
                "auto_search",
                status="lost",
                section="search",
                message="Celery 任务状态不可用，已标记为 lost",
                detail={"job_id": job_id, "error": str(exc)},
            )
    return row


def get_active_job_for_project(project_id: str) -> dict[str, Any] | None:
    row = get_active_job_record(project_id)
    if row:
        job_id = str(row["job_id"])
        reconciled = get_job(job_id, project_id=project_id) or row
        if str(reconciled.get("status") or "") in ACTIVE_STATUSES:
            reconciled = reconcile_orphan_inprocess_job(project_id, reconciled)
            if str(reconciled.get("status") or "") not in ACTIVE_STATUSES:
                return None
            rescued_id = maybe_rescue_stale_celery_job(project_id, job_id)
            if rescued_id:
                fresh = get_active_job_record(project_id)
                if fresh:
                    return get_job(str(fresh["job_id"]), project_id=project_id) or fresh
                return get_job(rescued_id, project_id=project_id)
            return reconciled
        return None
    mem = background_jobs.get_active_job_for_project(project_id)
    return mem if mem and str(mem.get("status") or "") in ACTIVE_STATUSES else None


def cancel_job(job_id: str, *, project_id: str | None = None) -> bool:
    row = read_job_record(project_id, job_id) if project_id else None
    if row and row.get("backend") == "celery" and row.get("celery_task_id"):
        try:
            _revoke_celery_task(str(row["celery_task_id"]))
            try:
                celery_state = str(_async_result(str(row["celery_task_id"])).state or "")
            except Exception:
                celery_state = "REVOKED"
            final_status = _status_after_cancel(celery_state)
            update_job_record(
                str(row["project_id"]),
                job_id,
                status=final_status,
                celery_state=celery_state,
                cancel_requested_at=utc_iso(),
                cancelled_at=utc_iso() if final_status == "cancelled" else None,
            )
            ok = True
        except Exception as exc:
            update_job_record(str(row["project_id"]), job_id, status="failed", error=f"cancel failed: {exc}")
            ok = False
    else:
        ok = background_jobs.cancel_job(job_id)
        if ok and project_id and row:
            update_job_record(project_id, job_id, status="cancelled", cancelled_at=utc_iso())
    if ok and project_id:
        record_action_event(
            project_id,
            "cancel_search",
            status="cancelled",
            section="search",
            message="自动搜索停止请求已发送",
            detail={"job_id": job_id},
        )
    return ok


def cancel_project_jobs(project_id: str) -> list[str]:
    cancelled: list[str] = []
    active = get_active_job_record(project_id)
    if active and cancel_job(str(active["job_id"]), project_id=project_id):
        cancelled.append(str(active["job_id"]))
    cancelled.extend(background_jobs.cancel_project_jobs(project_id))
    if cancelled:
        record_action_event(
            project_id,
            "cancel_project_jobs",
            status="cancelled",
            section="mission",
            message=f"已请求停止 {len(cancelled)} 个后台任务",
            detail={"job_ids": cancelled},
        )
    return cancelled


def reconcile_active_job(project_id: str) -> dict[str, Any] | None:
    return get_active_job_for_project(project_id)


# AI Generated End
