# AI Generated Start
"""In-flight LLM progress for UI polling (token estimates + preview)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from xagent.shared.paths import project_dir


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _path(project_id: str):
    return project_dir(project_id) / "llm_activity.json"


def set_llm_activity(
    project_id: str,
    *,
    module: str,
    label: str,
    status: str = "thinking",
) -> dict[str, Any]:
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    doc = {
        "status": status,
        "module": module,
        "label": label,
        "token_count": 0,
        "char_count": 0,
        "preview": "",
        "started_at": _utc_iso(),
        "updated_at": _utc_iso(),
    }
    _path(project_id).write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    return doc


def update_llm_activity(
    project_id: str,
    *,
    delta_text: str = "",
    token_delta: int = 0,
) -> dict[str, Any] | None:
    path = _path(project_id)
    if not path.exists():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if doc.get("status") != "thinking":
        return doc
    doc["char_count"] = int(doc.get("char_count") or 0) + len(delta_text)
    doc["token_count"] = int(doc.get("token_count") or 0) + max(token_delta, len(delta_text) // 3)
    preview = str(doc.get("preview") or "") + delta_text
    doc["preview"] = preview[-400:] if len(preview) > 400 else preview
    doc["updated_at"] = _utc_iso()
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    return doc


def clear_llm_activity(project_id: str) -> None:
    path = _path(project_id)
    if path.exists():
        path.unlink()


def get_llm_activity(project_id: str) -> dict[str, Any] | None:
    path = _path(project_id)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
# AI Generated End
