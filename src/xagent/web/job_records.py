# AI Generated Start
"""Durable job records shared by Web, Celery workers, and UI snapshots."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from xagent.shared.file_io import atomic_write_json
from xagent.shared.json_util import sanitize_for_json
from xagent.shared.paths import project_dir
from xagent.shared.time_util import utc_iso

ACTIVE_STATUSES = frozenset({"queued", "running", "retrying", "cancelling"})
TERMINAL_STATUSES = frozenset({"completed", "failed", "cancelled", "lost"})


def job_dir(project_id: str) -> Path:
    return project_dir(project_id) / "agent_jobs"


def job_path(project_id: str, job_id: str) -> Path:
    return job_dir(project_id) / f"{job_id}.json"


def write_job_record(row: dict[str, Any]) -> dict[str, Any]:
    out = sanitize_for_json(dict(row))
    out.setdefault("created_at", utc_iso())
    out["updated_at"] = utc_iso()
    project_id = str(out.get("project_id") or "")
    job_id = str(out.get("job_id") or "")
    if not project_id or not job_id:
        raise ValueError("job record requires project_id and job_id")
    atomic_write_json(job_path(project_id, job_id), out)
    return out


def update_job_record(project_id: str, job_id: str, **fields: Any) -> dict[str, Any]:
    row = read_job_record(project_id, job_id) or {"project_id": project_id, "job_id": job_id}
    row.update(fields)
    return write_job_record(row)


def read_job_record(project_id: str, job_id: str) -> dict[str, Any] | None:
    path = job_path(project_id, job_id)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return sanitize_for_json(data) if isinstance(data, dict) else None


def list_job_records(project_id: str) -> list[dict[str, Any]]:
    root = job_dir(project_id)
    if not root.exists():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(root.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            rows.append(sanitize_for_json(data))
    return rows


def get_active_job_record(project_id: str) -> dict[str, Any] | None:
    for row in list_job_records(project_id):
        status = str(row.get("status") or "")
        if status in ACTIVE_STATUSES:
            return row
    return None


def mark_job_lost(project_id: str, job_id: str, reason: str) -> dict[str, Any]:
    return update_job_record(project_id, job_id, status="lost", error=reason, lost_at=utc_iso())


def get_latest_failed_job(project_id: str, *, max_age_sec: float = 7200) -> dict[str, Any] | None:
    from datetime import datetime, timezone

    def _age(ts: str | None) -> float:
        if not ts:
            return 1e9
        try:
            dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds())
        except ValueError:
            return 1e9

    for row in list_job_records(project_id):
        if str(row.get("status") or "") != "failed":
            continue
        ts = str(row.get("updated_at") or row.get("created_at") or "")
        if _age(ts) > max_age_sec:
            continue
        return row
    return None


# AI Generated End
