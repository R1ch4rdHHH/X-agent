# AI Generated Start
"""Mission event store used by UI snapshots and long-running actions."""

from __future__ import annotations

import json
import uuid
from typing import Any

from xagent.shared.file_io import atomic_write_text
from xagent.shared.json_util import sanitize_for_json
from xagent.shared.paths import project_dir
from xagent.shared.time_util import utc_iso


EVENT_FILE = "mission_events.jsonl"


def _event_path(project_id: str):
    return project_dir(project_id) / EVENT_FILE


def append_event(
    project_id: str,
    kind: str,
    *,
    section: str = "mission",
    status: str = "info",
    message: str = "",
    detail: dict[str, Any] | None = None,
    action_id: str | None = None,
) -> dict[str, Any]:
    event = sanitize_for_json(
        {
            "event_id": str(uuid.uuid4()),
            "action_id": action_id,
            "project_id": project_id,
            "kind": kind,
            "section": section,
            "status": status,
            "message": message,
            "detail": detail or {},
            "ts": utc_iso(),
        }
    )
    path = _event_path(project_id)
    previous = ""
    if path.exists():
        previous = path.read_text(encoding="utf-8")
        if previous and not previous.endswith("\n"):
            previous += "\n"
    atomic_write_text(path, previous + json.dumps(event, ensure_ascii=False) + "\n")
    return event


def list_events(project_id: str, *, tail: int = 80) -> list[dict[str, Any]]:
    path = _event_path(project_id)
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines()[-tail:]:
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            rows.append(sanitize_for_json(item))
    return rows


def record_action_event(
    project_id: str,
    action: str,
    *,
    status: str = "started",
    message: str = "",
    detail: dict[str, Any] | None = None,
    section: str = "mission",
    action_id: str | None = None,
) -> dict[str, Any]:
    return append_event(
        project_id,
        f"action_{status}",
        section=section,
        status=status,
        message=message or action,
        detail={"action": action, **(detail or {})},
        action_id=action_id,
    )


# AI Generated End
