# AI Generated Start
"""In-memory snapshot read model with content revision (P2 lite projector)."""

from __future__ import annotations

import hashlib
import threading
import time
from typing import Any, Callable

_lock = threading.Lock()
_payload: dict[str, tuple[str, float, dict[str, Any]]] = {}


def _fingerprint(project_id: str) -> str:
    from xagent.shared.paths import project_dir

    root = project_dir(project_id)
    parts: list[str] = []
    for name in ("activity.log", "workflow_state.json", "ui_state.json"):
        p = root / name
        if p.exists():
            parts.append(f"{name}:{p.stat().st_mtime_ns}:{p.stat().st_size}")
    jobs = root / "jobs"
    if jobs.is_dir():
        try:
            latest = max((f.stat().st_mtime_ns for f in jobs.glob("*.json")), default=0)
            parts.append(f"jobs:{latest}")
        except ValueError:
            pass
    raw = "|".join(parts) or project_id
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def snapshot_revision(project_id: str) -> int:
    return int(_fingerprint(project_id), 16) % (2**31 - 1)


def get_or_build_snapshot(
    project_id: str,
    builder: Callable[[], dict[str, Any]],
    *,
    ttl_sec: float = 1.5,
) -> dict[str, Any]:
    fp = _fingerprint(project_id)
    rev = int(fp, 16) % (2**31 - 1)
    now = time.monotonic()
    with _lock:
        hit = _payload.get(project_id)
        if hit is not None and hit[0] == fp and now - hit[1] < ttl_sec:
            out = dict(hit[2])
            out["revision"] = rev
            return out
    snap = builder()
    snap["revision"] = rev
    with _lock:
        _payload[project_id] = (fp, now, snap)
    return snap


def invalidate_snapshot(project_id: str) -> None:
    with _lock:
        _payload.pop(project_id, None)
# AI Generated End
