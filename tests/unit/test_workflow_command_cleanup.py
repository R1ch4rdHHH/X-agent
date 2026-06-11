# AI Generated Start
from pathlib import Path

from xagent.m1_task.project import create_project
from xagent.m1_task.task_spec import write_task_spec
from xagent.m11_workflow.engine import advance_workflow, transition
from xagent.shared.types import ProjectState


FIX = Path(__file__).resolve().parents[1] / "fixtures" / "data"


def test_advance_does_not_execute_search_round_in_searching(project_env, monkeypatch):
    pid = create_project([], str(FIX / "churn_small.csv"))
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
    transition(pid, ProjectState.SEARCHING, "test")
    called = {"run": 0}
    monkeypatch.setattr("xagent.m6_loop.agent_loop.run_one_round", lambda *a, **k: called.__setitem__("run", 1))

    after = advance_workflow(pid)

    assert after == ProjectState.SEARCHING
    assert called["run"] == 0
# AI Generated End
