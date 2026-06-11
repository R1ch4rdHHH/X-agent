# AI Generated Start
"""Project-scoped execution locks.

The lock is intentionally filesystem-backed so the development profile works
without Redis while still protecting multiple local web/worker processes.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from xagent.shared.paths import project_dir


class ProjectLockError(RuntimeError):
    """Raised when a project execution lock cannot be acquired."""


def _lock_path(project_id: str) -> Path:
    root = project_dir(project_id) / "runtime"
    root.mkdir(parents=True, exist_ok=True)
    return root / "project.lock"


@contextmanager
def project_lock(project_id: str, *, blocking: bool = False) -> Iterator[None]:
    import fcntl

    path = _lock_path(project_id)
    with path.open("a+", encoding="utf-8") as handle:
        flags = fcntl.LOCK_EX
        if not blocking:
            flags |= fcntl.LOCK_NB
        try:
            fcntl.flock(handle.fileno(), flags)
        except BlockingIOError as exc:
            raise ProjectLockError(f"project {project_id} already has an active command") from exc
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
# AI Generated End
