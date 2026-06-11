# AI Generated Start
"""Training subprocess progress hooks (stdout markers + optional progress file)."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def report_progress(pct: int, message: str = "") -> None:
    pct = max(0, min(100, int(pct)))
    msg = (message or "").replace("\n", " ").strip()
    line = f"XAGENT_PROGRESS pct={pct} msg={msg}"
    print(line, flush=True)
    path = os.environ.get("XAGENT_PROGRESS_FILE")
    if path:
        payload = {
            "pct": pct,
            "message": msg,
            "updated_at": _utc_iso(),
        }
        Path(path).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def log_line(text: str) -> None:
    print(text, flush=True)
# AI Generated End
