# AI Generated Start
"""Aggregated UI payload for a single project (reduces frontend polling)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from xagent.web.services.mission_service import build_project_snapshot
from xagent.web.snapshot_cache import get_or_build_snapshot, snapshot_revision


def _parse_sections(sections: str | None) -> frozenset[str] | None:
    if not sections or not str(sections).strip():
        return None
    return frozenset(s.strip().lower() for s in str(sections).split(",") if s.strip())


def build_ui_snapshot(
    project_id: str,
    *,
    sections: str | None = None,
    mode: str = "full",
    use_cache: bool = True,
) -> dict[str, Any]:
    poll_mode = str(mode).lower() in ("poll", "lite", "core")
    sec = _parse_sections(sections)

    def _build() -> dict[str, Any]:
        snap = build_project_snapshot(project_id, sections=sec, poll_mode=poll_mode)
        return {
            "project_id": project_id,
            "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "snapshot_mode": "poll" if poll_mode else "full",
            **snap,
        }

    if use_cache and poll_mode:
        return get_or_build_snapshot(project_id, _build, ttl_sec=1.5)
    out = _build()
    out["revision"] = snapshot_revision(project_id)
    return out


def current_snapshot_revision(project_id: str) -> int:
    return snapshot_revision(project_id)
# AI Generated End
