# AI Generated Start
"""Project runtime read helpers.

This module is the first step toward a single runtime source of truth.  It keeps
the public web API stable while centralizing active-job and lock decisions.
"""

from __future__ import annotations

from typing import Any

from xagent.web.job_records import ACTIVE_STATUSES


def active_job(project_id: str) -> dict[str, Any] | None:
    from xagent.web.job_service import get_active_job_for_project

    return get_active_job_for_project(project_id)


def pending_job_is_active(project_id: str, pending: dict[str, Any] | None) -> bool:
    if not pending:
        return False
    job_id = str(pending.get("job_id") or "")
    if job_id:
        from xagent.web.job_service import get_job

        row = get_job(job_id, project_id=project_id)
        return bool(row and str(row.get("status") or "") in ACTIVE_STATUSES)
    row = active_job(project_id)
    return bool(row and str(row.get("status") or "") in ACTIVE_STATUSES)


def project_has_active_job(project_id: str) -> bool:
    row = active_job(project_id)
    return bool(row and str(row.get("status") or "") in ACTIVE_STATUSES)
# AI Generated End
