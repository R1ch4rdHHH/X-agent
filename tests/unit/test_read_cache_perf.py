# AI Generated Start
import time

from xagent.web.job_service import _queue_health_uncached, queue_health
from xagent.web.read_cache import cached_get, clear_all


def test_cached_get_reuses_value(monkeypatch):
    clear_all()
    calls = {"n": 0}

    def factory():
        calls["n"] += 1
        return {"x": calls["n"]}

    a = cached_get("k", 30.0, factory)
    b = cached_get("k", 30.0, factory)
    assert a == b == {"x": 1}
    assert calls["n"] == 1


def test_queue_health_uses_cache(monkeypatch):
    clear_all()
    monkeypatch.setattr(
        "xagent.web.job_service._queue_health_uncached",
        lambda: {"backend": "celery", "worker_online": True},
    )
    q1 = queue_health()
    q2 = queue_health()
    assert q1 == q2


def test_snapshot_revision_stable_same_project(project_env):
    from xagent.web.snapshot_cache import snapshot_revision

    pid = "proj_rev_stable01"
    (project_env / "projects" / pid).mkdir(parents=True)
    r1 = snapshot_revision(pid)
    r2 = snapshot_revision(pid)
    assert r1 == r2
# AI Generated End
