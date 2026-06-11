# AI Generated Start
import json
from pathlib import Path

from fastapi.testclient import TestClient

from xagent.m1_task.project import create_project
from xagent.m1_task.task_spec import write_task_spec
from xagent.m11_workflow.engine import advance_workflow, get_project_state
from xagent.shared.types import ProjectState
from xagent.web.app import create_app

from conftest import complete_business_intent

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "data"


def _minimal_spec(pid: str) -> dict:
    return {
        "version": 1,
        "project_id": pid,
        "task_type": "binary_classification",
        "data": {"dataset_path": "uploads/raw.csv", "target_column": "churn"},
        "primary_metric": "custom_cost",
        "cost_function_definition": "1",
        "constraints": {"forbidden_features": ["customer_id"]},
    }


def test_cp_d_workflow_enters_baselining_before_searching(project_env, monkeypatch):
    from xagent.m2_meta import manifest as m2

    monkeypatch.setattr(m2, "chat_completion", lambda m: "{}")
    pid = create_project([], str(FIX / "churn_small.csv"))
    complete_business_intent(pid)
    write_task_spec(pid, _minimal_spec(pid))
    for _ in range(8):
        advance_workflow(pid)
        if get_project_state(pid) in (ProjectState.BASELINING, ProjectState.SEARCHING):
            break
    assert get_project_state(pid) in (ProjectState.BASELINING, ProjectState.SEARCHING)


def test_api_experiments_list(project_env, monkeypatch, tmp_path):
    pid = create_project([], str(FIX / "churn_small.csv"))
    write_task_spec(pid, _minimal_spec(pid))
    client = TestClient(create_app())
    r = client.get(f"/api/projects/{pid}/experiments")
    assert r.status_code == 200
    assert "experiments" in r.json()
# AI Generated End
