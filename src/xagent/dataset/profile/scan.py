# AI Generated Start
"""Run profile scan and persist layout.json."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.dataset.paths import layout_path
from xagent.dataset.profile.scanners import scan_path


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def scan_dataset_path(path: Path, *, project_id: str | None = None) -> dict[str, Any]:
    layout = scan_path(path)
    layout["scanned_at"] = _utc_iso()
    if project_id:
        layout["project_id"] = project_id
        lp = layout_path(project_id)
        lp.parent.mkdir(parents=True, exist_ok=True)
        lp.write_text(json.dumps(layout, ensure_ascii=False, indent=2), encoding="utf-8")
    return layout


def load_layout(project_id: str) -> dict[str, Any] | None:
    lp = layout_path(project_id)
    if not lp.exists():
        return None
    try:
        return json.loads(lp.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None

# AI Generated End
