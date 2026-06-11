# AI Generated Start
"""Process-local TTL caches for expensive read paths (queue inspect, parquet)."""

from __future__ import annotations

import threading
import time
from typing import Any, Callable, TypeVar

T = TypeVar("T")

_lock = threading.Lock()
_entries: dict[str, tuple[float, Any]] = {}


def cached_get(key: str, ttl_sec: float, factory: Callable[[], T]) -> T:
    now = time.monotonic()
    with _lock:
        hit = _entries.get(key)
        if hit is not None and now - hit[0] < ttl_sec:
            return hit[1]  # type: ignore[return-value]
    value = factory()
    with _lock:
        _entries[key] = (now, value)
    return value


def invalidate(key: str) -> None:
    with _lock:
        _entries.pop(key, None)


def invalidate_prefix(prefix: str) -> None:
    with _lock:
        for k in list(_entries.keys()):
            if k.startswith(prefix):
                del _entries[k]


def clear_all() -> None:
    with _lock:
        _entries.clear()
# AI Generated End
