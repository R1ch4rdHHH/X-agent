# AI Generated Start
import json
from pathlib import Path

from xagent.m1_task.project import create_project
from xagent.m1_task.task_spec import load_task_spec, revise_task_spec, write_task_spec
from xagent.m5_reflection.challenge import apply_auto_fix, challenge_task
from xagent.m11_workflow.engine import advance_workflow, get_project_state
from xagent.shared.types import ProjectState

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "data"


def _mock_challenge(_messages):
    return json.dumps(
        {
            "challenges": [{"severity": "high", "description": "leakage risk", "suggestion": "drop column"}],
            "auto_fixable": True,
            "proposed_spec_delta": {
                "constraints": {"forbidden_features": ["customer_id", "future_churn_score"]}
            },
        }
    )


def test_cp_e_challenge_and_revise(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m5_reflection.challenge.chat_completion", _mock_challenge)
    pid = create_project([], str(FIX / "churn_small.csv"))
    write_task_spec(
        pid,
        {
            "version": 1,
            "project_id": pid,
            "task_type": "binary_classification",
            "data": {"target_column": "churn"},
            "constraints": {"forbidden_features": ["customer_id"]},
        },
    )
    report = challenge_task(pid)
    assert report.challenges
    assert report.auto_fixable
    revised = apply_auto_fix(pid, report)
    assert revised
    spec = load_task_spec(pid)
    assert "future_churn_score" in spec["constraints"]["forbidden_features"]
    assert spec["version"] == 2


def test_cp_e_workflow_task_review_ack(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m5_reflection.challenge.chat_completion", _mock_challenge)
    monkeypatch.setattr("xagent.m2_meta.manifest.chat_completion", lambda m: "{}")
    pid = create_project([], str(FIX / "churn_small.csv"))
    write_task_spec(
        pid,
        {
            "version": 1,
            "project_id": pid,
            "task_type": "binary_classification",
            "data": {"target_column": "churn"},
            "constraints": {"forbidden_features": []},
        },
    )
    from xagent.m11_workflow.engine import transition

    transition(pid, ProjectState.TASK_REVIEW, "test", challenge_done=True)
    advance_workflow(pid, user_ack_task_review=True)
    assert get_project_state(pid) == ProjectState.SEARCHING
# AI Generated End
