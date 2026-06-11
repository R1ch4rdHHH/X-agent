# AI Generated Start
"""Background Agent Loop jobs (thread pool, in-process)."""

from __future__ import annotations

import json
import threading
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.m6_loop.agent_loop import run_until_budget
from xagent.m6_loop.directive import SearchBudgetExhausted
from xagent.shared.json_util import sanitize_for_json
from xagent.shared.paths import project_dir
from xagent.web.ui_state import clear_pending_task, set_loop_phase, set_pending_task

_jobs_lock = threading.Lock()
_jobs: dict[str, dict[str, Any]] = {}
_cancel_requested: set[str] = set()


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _job_path(project_id: str, job_id: str) -> Path:
    return project_dir(project_id) / "agent_jobs" / f"{job_id}.json"


def _persist_job(row: dict[str, Any]) -> None:
    pid = str(row.get("project_id") or "")
    jid = str(row.get("job_id") or "")
    if not pid or not jid:
        return
    out = sanitize_for_json(dict(row))
    out["updated_at"] = _utc_iso()
    path = _job_path(pid, jid)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


def load_job_record(project_id: str, job_id: str) -> dict[str, Any] | None:
    path = _job_path(project_id, job_id)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def reconcile_job_pending(project_id: str, pending: dict[str, Any]) -> bool:
    """True when background job is done or lost (pending should clear)."""
    job_id = str(pending.get("job_id") or "")
    if not job_id:
        return True
    row = get_job(job_id) or load_job_record(project_id, job_id)
    if not row:
        return True
    return str(row.get("status", "")) in ("completed", "failed", "cancelled")


def _is_cancelled(job_id: str) -> bool:
    with _jobs_lock:
        return job_id in _cancel_requested


def start_agent_loop_run(
    project_id: str,
    *,
    max_rounds: int = 5,
) -> str:
    job_id = str(uuid.uuid4())
    row = {
        "job_id": job_id,
        "project_id": project_id,
        "status": "queued",
        "rounds": [],
        "max_rounds": max_rounds,
    }
    with _jobs_lock:
        _jobs[job_id] = dict(row)
        _cancel_requested.discard(job_id)
    _persist_job(row)

    set_pending_task(
        project_id,
        "auto_search",
        phase="queued",
        label=f"自动搜索排队中（最多 {max_rounds} 轮）…",
        extra={"job_id": job_id},
    )

    def worker() -> None:
        with _jobs_lock:
            _jobs[job_id]["status"] = "running"
        _persist_job(_jobs[job_id])
        try:

            def phase_cb(phase: str, label: str) -> None:
                set_loop_phase(project_id, phase, label)

            def _should_cancel() -> bool:
                return _is_cancelled(job_id)

            results = run_until_budget(
                project_id,
                max_rounds=max_rounds,
                phase_callback=phase_cb,
                should_cancel=_should_cancel,
                job_id=job_id,
            )
            with _jobs_lock:
                if _is_cancelled(job_id):
                    _jobs[job_id]["status"] = "cancelled"
                else:
                    _jobs[job_id]["status"] = "completed"
                _jobs[job_id]["rounds"] = [asdict(r) for r in results]
            _persist_job(_jobs[job_id])
        except SearchBudgetExhausted as exc:
            with _jobs_lock:
                st = "cancelled" if _is_cancelled(job_id) else "completed"
                _jobs[job_id]["status"] = st
                _jobs[job_id]["note"] = str(exc)
            _persist_job(_jobs[job_id])
        except Exception as exc:
            with _jobs_lock:
                _jobs[job_id]["status"] = "failed"
                _jobs[job_id]["error"] = str(exc)
            _persist_job(_jobs[job_id])
        finally:
            with _jobs_lock:
                _cancel_requested.discard(job_id)
                _persist_job(_jobs[job_id])
                job_status = str(_jobs.get(job_id, {}).get("status") or "")
            clear_pending_task(project_id)
            if job_status == "completed":
                from xagent.m5_reflection.search_summary import maybe_generate_search_summary_after_search

                maybe_generate_search_summary_after_search(project_id)

    threading.Thread(target=worker, daemon=True).start()
    return job_id


def get_job(job_id: str, *, project_id: str | None = None) -> dict[str, Any] | None:
    with _jobs_lock:
        row = _jobs.get(job_id)
        if row:
            return sanitize_for_json(dict(row))
    if project_id:
        disk = load_job_record(project_id, job_id)
        if disk:
            return sanitize_for_json(disk)
    return None


def get_active_job_for_project(project_id: str) -> dict[str, Any] | None:
    with _jobs_lock:
        for row in _jobs.values():
            if row.get("project_id") != project_id:
                continue
            if row.get("status") in ("queued", "running"):
                return dict(row)
    return None


def cancel_job(job_id: str) -> bool:
    with _jobs_lock:
        row = _jobs.get(job_id)
        if not row:
            return False
        if row.get("status") in ("completed", "failed", "cancelled"):
            return False
        _cancel_requested.add(job_id)
        row["status"] = "cancelling"
        return True


def cancel_project_jobs(project_id: str) -> list[str]:
    cancelled: list[str] = []
    with _jobs_lock:
        for jid, row in list(_jobs.items()):
            if row.get("project_id") != project_id:
                continue
            if row.get("status") in ("queued", "running", "cancelling"):
                _cancel_requested.add(jid)
                row["status"] = "cancelling"
                cancelled.append(jid)
    return cancelled
# AI Generated End
