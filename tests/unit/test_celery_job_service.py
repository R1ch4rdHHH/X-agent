# AI Generated Start
from xagent.web import job_service
from xagent.web.event_store import list_events
from xagent.web.job_records import read_job_record, write_job_record
from xagent.web.sessions import write_session_meta


def _cfg(backend="celery", fallback=True):
    return {
        "queue": {
            "backend": backend,
            "broker_url": "redis://localhost:6379/0",
            "result_backend": "redis://localhost:6379/1",
            "fallback_inprocess": fallback,
        },
        "storage": {},
        "search": {"budget_total": 5},
    }


def test_celery_submit_falls_back_to_inprocess(project_env, monkeypatch):
    pid = "proj_celery_fallback01"
    (project_env / "projects" / pid).mkdir(parents=True)
    write_session_meta(pid, dataset_name="demo.csv", source="upload", dataset_path="/tmp/demo.csv")
    monkeypatch.setattr("xagent.web.job_service.load_config", lambda *a, **k: _cfg(fallback=True))
    monkeypatch.setattr("xagent.web.job_service.celery_workers_online", lambda **k: True)
    def _inproc(project_id, max_rounds=5):
        write_job_record(
            {
                "project_id": project_id,
                "job_id": "inproc-job",
                "status": "running",
                "backend": "inprocess",
                "max_rounds": max_rounds,
                "task_type": "auto_search",
            }
        )
        return "inproc-job"

    monkeypatch.setattr("xagent.web.background_jobs.start_agent_loop_run", _inproc)
    monkeypatch.setattr(
        "xagent.worker.tasks.run_agent_loop_task.apply_async",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("redis unavailable")),
    )

    job_id = job_service.start_agent_loop_run(pid, max_rounds=2)

    assert job_id == "inproc-job"
    row = read_job_record(pid, "inproc-job")
    assert row["backend"] == "inprocess"
    assert list_events(pid)[-1]["message"] in ("自动搜索已排队（最多 2 轮）", "Celery 不可用，已回退到进程内执行")


class _FakeResult:
    def __init__(self, state, result=None):
        self.state = state
        self.result = result

    def failed(self):
        return self.state == "FAILURE"

    def successful(self):
        return self.state == "SUCCESS"


def test_celery_async_result_maps_to_job_status(project_env, monkeypatch):
    pid = "proj_celery_status01"
    (project_env / "projects" / pid).mkdir(parents=True)
    monkeypatch.setattr("xagent.web.job_service.load_config", lambda *a, **k: _cfg())
    monkeypatch.setattr(
        "xagent.web.job_service._async_result",
        lambda _task_id: _FakeResult("STARTED"),
    )
    write_job_record(
        {
            "project_id": pid,
            "job_id": "job-1",
            "celery_task_id": "celery-1",
            "backend": "celery",
            "status": "queued",
        }
    )

    row = job_service.get_job("job-1", project_id=pid)

    assert row["status"] == "running"
    assert row["celery_state"] == "STARTED"


def test_celery_cancel_revoke_writes_record_and_event(project_env, monkeypatch):
    pid = "proj_celery_cancel01"
    (project_env / "projects" / pid).mkdir(parents=True)
    monkeypatch.setattr("xagent.web.job_service.load_config", lambda *a, **k: _cfg())
    revoked = []
    monkeypatch.setattr("xagent.web.job_service._revoke_celery_task", lambda task_id: revoked.append(task_id))
    write_job_record(
        {
            "project_id": pid,
            "job_id": "job-2",
            "celery_task_id": "celery-2",
            "backend": "celery",
            "status": "running",
        }
    )

    ok = job_service.cancel_job("job-2", project_id=pid)

    assert ok is True
    assert revoked == ["celery-2"]
    assert read_job_record(pid, "job-2")["status"] == "cancelled"
    assert list_events(pid)[-1]["status"] == "cancelled"


def test_celery_cancel_pending_not_reverted_to_queued(project_env, monkeypatch):
    pid = "proj_celery_cancel02"
    (project_env / "projects" / pid).mkdir(parents=True)
    monkeypatch.setattr("xagent.web.job_service.load_config", lambda *a, **k: _cfg())
    monkeypatch.setattr("xagent.web.job_service._revoke_celery_task", lambda _task_id: None)
    monkeypatch.setattr(
        "xagent.web.job_service._async_result",
        lambda _task_id: _FakeResult("PENDING"),
    )
    write_job_record(
        {
            "project_id": pid,
            "job_id": "job-pending",
            "celery_task_id": "celery-pending",
            "backend": "celery",
            "status": "running",
        }
    )

    job_service.cancel_job("job-pending", project_id=pid)
    row = job_service.get_job("job-pending", project_id=pid)

    assert row["status"] == "cancelled"
    assert row["celery_state"] == "PENDING"
    assert job_service.get_active_job_for_project(pid) is None


def test_celery_orphan_running_job_marks_lost(project_env, monkeypatch):
    pid = "proj_celery_lost01"
    (project_env / "projects" / pid).mkdir(parents=True)
    monkeypatch.setattr("xagent.web.job_service.load_config", lambda *a, **k: _cfg())

    def boom(_task_id):
        raise RuntimeError("redis down")

    monkeypatch.setattr("xagent.web.job_service._async_result", boom)
    write_job_record(
        {
            "project_id": pid,
            "job_id": "job-3",
            "celery_task_id": "celery-3",
            "backend": "celery",
            "status": "running",
        }
    )

    row = job_service.get_job("job-3", project_id=pid)

    assert row["status"] == "lost"
    assert "redis down" in row["error"]
    assert list_events(pid)[-1]["status"] == "lost"


def test_celery_submit_skips_queue_when_no_worker(project_env, monkeypatch):
    pid = "proj_celery_noworker01"
    (project_env / "projects" / pid).mkdir(parents=True)
    monkeypatch.setattr("xagent.web.job_service.load_config", lambda *a, **k: _cfg(fallback=True))
    monkeypatch.setattr("xagent.web.job_service.celery_workers_online", lambda **k: False)
    started = []

    def _fake_inprocess(project_id, max_rounds=5):
        started.append((project_id, max_rounds))
        write_job_record(
            {
                "project_id": project_id,
                "job_id": "inproc-direct",
                "status": "running",
                "backend": "inprocess",
                "max_rounds": max_rounds,
                "task_type": "run_search",
            }
        )
        return "inproc-direct"

    monkeypatch.setattr("xagent.web.job_service._start_inprocess", _fake_inprocess)
    job_id = job_service.start_agent_loop_run(pid, max_rounds=1)

    assert started == [(pid, 1)]
    assert job_id == "inproc-direct"
    messages = [e["message"] for e in list_events(pid)]
    assert "未检测到 Celery Worker，已直接使用进程内执行" in messages


def test_stale_celery_pending_rescues_to_inprocess(project_env, monkeypatch):
    pid = "proj_celery_rescue01"
    (project_env / "projects" / pid).mkdir(parents=True)
    monkeypatch.setattr("xagent.web.job_service.load_config", lambda *a, **k: _cfg(fallback=True))
    monkeypatch.setattr("xagent.web.job_service._age_seconds", lambda ts: 120.0 if ts else 0.0)
    monkeypatch.setattr("xagent.web.job_service._revoke_celery_task", lambda _task_id: None)
    monkeypatch.setattr(
        "xagent.web.job_service._async_result",
        lambda _task_id: _FakeResult("PENDING"),
    )
    started = []

    def _fake_inprocess(project_id, max_rounds=5):
        started.append((project_id, max_rounds))
        write_job_record(
            {
                "project_id": project_id,
                "job_id": "inproc-rescue",
                "status": "running",
                "backend": "inprocess",
                "max_rounds": max_rounds,
                "task_type": "run_search",
            }
        )
        return "inproc-rescue"

    monkeypatch.setattr("xagent.web.job_service._start_inprocess", _fake_inprocess)
    write_job_record(
        {
            "project_id": pid,
            "job_id": "job-stale",
            "celery_task_id": "celery-stale",
            "backend": "celery",
            "status": "queued",
            "max_rounds": 1,
            "task_type": "run_search",
            "created_at": "2026-01-01T00:00:00Z",
        }
    )

    row = job_service.get_active_job_for_project(pid)

    assert started == [(pid, 1)]
    assert row is not None
    assert row["job_id"] == "inproc-rescue"
    assert read_job_record(pid, "job-stale")["status"] == "lost"


def test_orphan_inprocess_job_reconciled(project_env, monkeypatch):
    pid = "proj_orphan_inproc01"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    monkeypatch.setattr("xagent.web.job_service._age_seconds", lambda _ts: 300.0)
    write_job_record(
        {
            "project_id": pid,
            "job_id": "job-orphan",
            "status": "queued",
            "backend": "inprocess",
            "created_at": "2026-01-01T00:00:00Z",
        }
    )
    (root / "search_rounds.jsonl").write_text(
        '{"finished_at": "2026-01-01T01:00:00Z", "status": "succeeded"}\n',
        encoding="utf-8",
    )
    assert job_service.get_active_job_for_project(pid) is None
    row = read_job_record(pid, "job-orphan")
    assert row["status"] == "completed"
# AI Generated End
