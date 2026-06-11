# AI Generated Start
from xagent.web import job_service
from xagent.web.job_records import write_job_record


def test_force_inprocess_after_backbone_slot_failure(project_env, monkeypatch):
    pid = "proj_force_inproc01"
    (project_env / "projects" / pid).mkdir(parents=True)
    write_job_record(
        {
            "project_id": pid,
            "job_id": "old-fail",
            "status": "failed",
            "backend": "celery",
            "error": "'unknown slot: backbone'",
            "updated_at": "2026-05-29T10:00:00Z",
        }
    )
    monkeypatch.setattr("xagent.web.job_service.load_config", lambda *a, **k: {"queue": {"backend": "celery", "fallback_inprocess": True}})
    assert job_service._should_force_inprocess_after_failures(pid)

# AI Generated End
