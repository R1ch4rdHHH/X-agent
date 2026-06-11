# AI Generated Start
from fastapi.testclient import TestClient

from xagent.shared.types import ProjectState
from xagent.web.app import create_app
from xagent.web.event_store import append_event, list_events
from xagent.web.sessions import write_session_meta
from xagent.web.ui_snapshot import build_ui_snapshot


def _write_workflow_state(project_env, pid, state):
    path = project_env / "projects" / pid / "workflow_state.json"
    path.write_text(f'{{"state": "{state}", "reason": "test"}}', encoding="utf-8")


def test_event_store_roundtrip(project_env):
    pid = "proj_event_contract01"
    (project_env / "projects" / pid).mkdir(parents=True)
    event = append_event(pid, "action_started", section="search", status="started", message="search begins")
    rows = list_events(pid)
    assert rows[-1]["event_id"] == event["event_id"]
    assert rows[-1]["section"] == "search"


def test_ui_snapshot_contract_contains_sections_actions_events(project_env):
    pid = "proj_snapshot_contract01"
    (project_env / "projects" / pid).mkdir(parents=True)
    write_session_meta(pid, dataset_name="demo.csv", source="upload", dataset_path="/tmp/demo.csv")
    _write_workflow_state(project_env, pid, ProjectState.SEARCHING.value)
    append_event(pid, "action_started", section="search", status="started", message="round 1")

    snap = build_ui_snapshot(pid)

    assert snap["project_id"] == pid
    assert snap["mission"]["workflow_state"] == "searching"
    assert any(s["id"] == "search" for s in snap["sections"])
    assert snap["actions"]["primary"]["id"] == "run_search"
    assert snap["events"][-1]["message"] == "round 1"


def test_snapshot_route_is_available(project_env):
    pid = "proj_snapshot_route01"
    (project_env / "projects" / pid).mkdir(parents=True)
    write_session_meta(pid, dataset_name="demo.csv", source="upload", dataset_path="/tmp/demo.csv")
    _write_workflow_state(project_env, pid, ProjectState.TASK_REVIEW.value)

    client = TestClient(create_app())
    res = client.get(f"/api/projects/{pid}/ui-snapshot")

    assert res.status_code == 200
    body = res.json()
    assert body["actions"]["primary"]["id"] == "review"
    assert body["actions"]["review_required"] is True
    assert body["actions"]["can_run_search"] is False
    assert body["attention_queue"][0]["kind"] == "review"
# AI Generated End
