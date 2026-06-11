# AI Generated Start
"""Per-project LLM call audit log (JSONL)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.shared.paths import project_dir

_MAX_LINES = 200


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _trace_path(project_id: str) -> Path:
    return project_dir(project_id) / "llm_traces.jsonl"


def _summarize_messages(messages: list[dict[str, str]]) -> str:
    parts: list[str] = []
    for m in messages[:3]:
        role = m.get("role", "?")
        content = str(m.get("content", ""))
        if len(content) > 400:
            content = content[:400] + "…"
        parts.append(f"[{role}] {content}")
    if len(messages) > 3:
        parts.append(f"… +{len(messages) - 3} messages")
    return "\n".join(parts)


def append_llm_trace(
    project_id: str,
    *,
    module: str,
    label: str,
    messages: list[dict[str, str]],
    response: str,
) -> None:
    if not project_id:
        return
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": _utc_iso(),
        "module": module,
        "label": label,
        "prompt_summary": _summarize_messages(messages),
        "messages": messages,
        "response_preview": (response[:2000] + "…") if len(response) > 2000 else response,
        "response_len": len(response),
    }
    path = _trace_path(project_id)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) > _MAX_LINES:
        path.write_text("\n".join(lines[-_MAX_LINES:]) + "\n", encoding="utf-8")


def list_llm_traces(project_id: str, *, tail: int = 40) -> list[dict[str, Any]]:
    path = _trace_path(project_id)
    if not path.exists():
        return []
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    out: list[dict[str, Any]] = []
    for ln in lines[-tail:]:
        try:
            out.append(json.loads(ln))
        except json.JSONDecodeError:
            continue
    return list(reversed(out))
# AI Generated End
