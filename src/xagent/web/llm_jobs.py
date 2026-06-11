# AI Generated Start
"""Background LLM jobs so HTTP handlers do not block the event loop (P1)."""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="xagent-llm-job")
_lock = threading.Lock()
_jobs: dict[str, dict[str, Any]] = {}


def submit_llm_job(
    project_id: str,
    kind: str,
    fn: Callable[[], Any],
) -> str:
    job_id = uuid.uuid4().hex[:12]
    with _lock:
        _jobs[job_id] = {
            "job_id": job_id,
            "project_id": project_id,
            "kind": kind,
            "status": "running",
        }

    def _run() -> None:
        try:
            result = fn()
            patch = {"status": "completed", "result": result}
        except Exception as exc:
            patch = {"status": "failed", "error": str(exc)}
        with _lock:
            row = _jobs.get(job_id) or {}
            row.update(patch)
            _jobs[job_id] = row

    _executor.submit(_run)
    return job_id


def get_llm_job(job_id: str, *, project_id: str | None = None) -> dict[str, Any] | None:
    with _lock:
        row = _jobs.get(job_id)
        if not row:
            return None
        if project_id and str(row.get("project_id")) != project_id:
            return None
        return dict(row)
# AI Generated End
