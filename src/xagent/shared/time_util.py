# AI Generated Start
"""Shared time helpers for persisted project state."""

from __future__ import annotations

from datetime import datetime, timezone


def utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# AI Generated End
