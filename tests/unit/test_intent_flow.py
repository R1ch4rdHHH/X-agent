# AI Generated Start
"""Business intent wizard flow."""

from conftest import complete_business_intent
from xagent.m1_task.intent import analyze_business_intent, is_intent_completed, load_intent_draft
from xagent.m1_task.project import bootstrap_project_data, create_project, generate_task_spec
from xagent.m11_workflow.engine import get_project_state
from xagent.shared.types import ProjectState


def test_bootstrap_awaiting_intent(project_env, monkeypatch):
    from pathlib import Path

    csv = Path(__file__).resolve().parents[1] / "fixtures" / "data" / "churn_small.csv"
    pid = create_project([], str(csv))
    bootstrap_project_data(pid)
    assert get_project_state(pid) == ProjectState.AWAITING_INTENT
    assert not is_intent_completed(pid)


def test_analyze_and_confirm_intent(project_env, monkeypatch):
    from pathlib import Path

    csv = Path(__file__).resolve().parents[1] / "fixtures" / "data" / "churn_small.csv"
    pid = create_project([], str(csv))
    bootstrap_project_data(pid)

    def fake_llm(_messages):
        return (
            '{"intent_summary":"降低流失漏报","business_goal":"预测客户流失",'
            '"cost_matrix":{"false_positive":{"description":"误报","cost":3},'
            '"false_negative":{"description":"漏报","cost":1000}},'
            '"deployment":"batch","constraints":[],"suggested_task_type":"binary_classification",'
            '"confidence":0.9,"rationale":"测试"}'
        )

    draft = analyze_business_intent(
        pid,
        model_paradigm="discriminative",
        task_family="classification",
        business_goal_text="预测 churn",
        llm_fn=fake_llm,
    )
    assert draft.get("model_paradigm") == "discriminative"
    assert load_intent_draft(pid) is not None
    complete_business_intent(pid)
    assert is_intent_completed(pid)
    spec = generate_task_spec(pid)
    assert spec.get("task_family") == "classification"
    assert spec.get("training_loss", {}).get("kind") == "bce"
    assert get_project_state(pid) == ProjectState.TASK_DEFINE
# AI Generated End
