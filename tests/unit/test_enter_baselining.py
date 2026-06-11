# AI Generated Start
from unittest.mock import patch

from xagent.m11_workflow.engine import advance_workflow, get_project_state
from xagent.m1_task.task_spec import write_task_spec
from xagent.shared.types import ProjectState
from xagent.m11_workflow.engine import transition
from conftest import complete_business_intent


def test_task_define_advance_starts_baseline_run(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m1_task.task_spec._llm_settings", lambda *a, **k: {"api_key": ""})
    pid = "proj_enter_bl01"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    (root / "uploads").mkdir()
    (root / "uploads" / "raw.csv").write_text("a,b,target\n1,2,0\n3,4,1\n", encoding="utf-8")
    write_task_spec(
        pid,
        {
            "version": 1,
            "project_id": pid,
            "task_type": "binary_classification",
            "data": {"target_column": "target"},
            "primary_metric": "custom_cost",
            "cost_function_definition": "0",
        },
    )
    complete_business_intent(pid)
    transition(pid, ProjectState.TASK_DEFINE, "test")
    called = {"n": 0}

    def _fake_ensure_run(project_id: str) -> bool:
        called["n"] += 1
        return True

    with patch("xagent.web.baseline_jobs.ensure_baseline_run", side_effect=_fake_ensure_run):
        after = advance_workflow(pid)
    assert after == ProjectState.BASELINING
    assert called["n"] == 1
    assert get_project_state(pid) == ProjectState.BASELINING
# AI Generated End
