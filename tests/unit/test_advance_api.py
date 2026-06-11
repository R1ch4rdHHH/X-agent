# AI Generated Start
from pathlib import Path

from fastapi.testclient import TestClient

from xagent.m1_task.project import create_project, generate_task_spec
from xagent.m1_task.task_spec import write_task_spec
from xagent.web.app import create_app


def test_advance_after_task_define(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m1_task.task_spec._llm_settings", lambda *a, **k: {"api_key": ""})
    csv = Path(__file__).resolve().parents[1] / "fixtures" / "data" / "churn_small.csv"
    pid = create_project([], str(csv))
    from xagent.m1_task.probe import run_data_probe

    run_data_probe(pid, csv)
    write_task_spec(
        pid,
        {
            "version": 1,
            "project_id": pid,
            "task_type": "binary_classification",
            "data": {"dataset_path": "uploads/raw.csv", "target_column": "churn"},
            "primary_metric": "custom_cost",
            "cost_function_definition": "0",
        },
    )
    from xagent.m11_workflow.engine import transition
    from xagent.shared.types import ProjectState

    transition(pid, ProjectState.TASK_DEFINE, "test")

    client = TestClient(create_app())
    r = client.post(f"/api/projects/{pid}/advance")
    assert r.status_code == 200, r.text
# AI Generated End
