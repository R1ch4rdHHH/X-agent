# AI Generated Start
"""Task review ack must not re-run challenge on first click."""

import json

from xagent.m11_workflow.engine import advance_workflow, get_project_state, transition
from xagent.m5_reflection.challenge import load_latest_challenge_report
from xagent.shared.types import ProjectState


def test_ack_review_single_step_after_baseline_challenge(project_env, monkeypatch):
    monkeypatch.setattr(
        "xagent.m5_reflection.challenge.chat_completion",
        lambda m: json.dumps(
            {
                "challenges": [{"severity": "low", "description": "ok", "suggestion": "go"}],
                "auto_fixable": False,
                "proposed_spec_delta": {},
            }
        ),
    )
    pid = "proj_review_ack01"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    (root / "reports").mkdir(exist_ok=True)
    (root / "reports" / "task_challenge_test.json").write_text(
        json.dumps(
            {
                "challenges": [{"severity": "high", "description": "test", "suggestion": "fix"}],
                "auto_fixable": False,
                "proposed_spec_delta": {},
            }
        ),
        encoding="utf-8",
    )
    transition(
        pid,
        ProjectState.TASK_REVIEW,
        "baseline task review",
        challenge_report=True,
        challenge_done=True,
    )
    assert get_project_state(pid) == ProjectState.TASK_REVIEW
    after = advance_workflow(pid, user_ack_task_review=True)
    assert after == ProjectState.SEARCHING
    assert load_latest_challenge_report(pid) is not None
# AI Generated End
