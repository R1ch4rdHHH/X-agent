# AI Generated Start
"""Persist search round metadata (Agent Loop)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.shared.paths import project_dir


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rounds_path(project_id: str) -> Path:
    return project_dir(project_id) / "search_rounds.jsonl"


def next_round_id(project_id: str) -> int:
    rounds = list_rounds(project_id)
    if not rounds:
        return 1
    return int(max(r["round_id"] for r in rounds)) + 1


def append_round(project_id: str, record: dict[str, Any]) -> None:
    path = rounds_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    if "started_at" not in record:
        record["started_at"] = _utc_iso()
    if "finished_at" not in record:
        record["finished_at"] = _utc_iso()
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def list_rounds(project_id: str, *, tail: int = 50) -> list[dict[str, Any]]:
    path = rounds_path(project_id)
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[dict[str, Any]] = []
    for line in lines[-tail:]:
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def get_round(project_id: str, round_id: int) -> dict[str, Any] | None:
    for r in list_rounds(project_id, tail=10_000):
        if int(r.get("round_id", 0)) == round_id:
            return r
    return None


def last_round(project_id: str) -> dict[str, Any] | None:
    rounds = list_rounds(project_id, tail=1)
    return rounds[-1] if rounds else None


def last_round_summary(project_id: str) -> str:
    r = last_round(project_id)
    if not r:
        return ""
    return str(r.get("round_summary") or r.get("proposal_brief") or "")
# AI Generated End
