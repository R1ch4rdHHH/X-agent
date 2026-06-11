# AI Generated Start
from xagent.shared.types import ProjectState
from xagent.web.contracts import build_actions
from xagent.web.services.mission_service import build_project_snapshot
from xagent.web.job_records import write_job_record
from xagent.web.sessions import write_session_meta


def test_actions_lock_on_active_job_without_pending_task():
    actions = build_actions(
        {
            "project_id": "proj_runtime_contract",
            "workflow_state": ProjectState.SEARCHING.value,
            "active_job": {"job_id": "job-1", "status": "running", "label": "单轮搜索"},
        }
    )

    assert actions["locked"] is True
    assert actions["primary"]["id"] == "wait"
    assert actions["primary"]["target_tab"] == "logs"


def test_round_review_waiting_blocks_search_actions():
    actions = build_actions(
        {
            "project_id": "proj_runtime_contract",
            "workflow_state": ProjectState.SEARCHING.value,
            "review": {"round_review_waiting": True},
            "pending_task": {"type": "round_review", "label": "本轮已完成，请审查"},
        }
    )

    assert actions["review_required"] is True
    assert actions["can_run_search"] is False
    assert actions["search_blocked_reason"]
    assert actions["primary"]["id"] == "review"
    assert actions["primary"]["target_tab"] == "review"


def test_searching_after_review_confirmed_allows_search():
    actions = build_actions(
        {
            "project_id": "proj_runtime_contract",
            "workflow_state": ProjectState.SEARCHING.value,
        }
    )

    assert actions["review_required"] is False
    assert actions["can_run_search"] is True
    assert actions["primary"]["id"] == "run_search"


def test_searching_with_review_draft_stays_run_search():
    actions = build_actions(
        {
            "project_id": "proj_runtime_contract",
            "workflow_state": ProjectState.SEARCHING.value,
            "review_session": {
                "draft": {
                    "search_guidance": {"count": 1},
                    "task_spec_delta": {"model": {"template_id": "wide_deep_v1"}},
                }
            },
        }
    )

    assert actions["primary"]["id"] == "run_search"
    assert actions["primary"]["command"] == "run_search"
    assert actions["primary"]["target_tab"] == "experiments"


def test_snapshot_exposes_schema_job_and_artifacts(project_env, monkeypatch):
    pid = "proj_snapshot_contract"
    (project_env / "projects" / pid).mkdir(parents=True)
    write_session_meta(pid, dataset_name="demo.csv", source="upload", dataset_path="/tmp/demo.csv")
    write_job_record(
        {
            "project_id": pid,
            "job_id": "job-1",
            "backend": "inprocess",
            "status": "running",
            "label": "单轮搜索",
        }
    )

    snapshot = build_project_snapshot(pid)

    assert snapshot["schema_version"] == 2
    assert snapshot["job"]["job_id"] == "job-1"
    assert snapshot["actions"]["locked"] is True
    assert "artifacts" in snapshot
# AI Generated End
