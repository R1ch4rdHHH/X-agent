# AI Generated Start
import pytest

from xagent.m1_task.intent import MODEL_PARADIGMS, analyze_business_intent


def test_causal_in_model_paradigms():
    assert "causal" in MODEL_PARADIGMS


def test_analyze_causal_intent_saves_template(project_env, monkeypatch):
    pid = "proj_causal_intent01"
    (project_env / "projects" / pid).mkdir(parents=True)
    (project_env / "projects" / pid / "uploads").mkdir(parents=True)
    (project_env / "projects" / pid / "uploads" / "d.csv").write_text(
        "treatment,outcome,x\n0,1,0.1\n1,0,0.2\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "xagent.m1_task.intent.chat_completion",
        lambda *a, **k: '{"intent_summary":"uplift","business_goal":"提升转化","cost_matrix":{"false_positive":{"description":"fp","cost":1},"false_negative":{"description":"fn","cost":10}},"deployment":"batch","constraints":[],"suggested_task_type":"binary_classification","confidence":0.9,"rationale":"因果"}',
    )
    draft = analyze_business_intent(
        pid,
        model_paradigm="causal",
        task_family="classification",
        business_goal_text="估计发券 uplift",
        preferred_template_id="dragonnet_v1",
    )
    assert draft["model_paradigm"] == "causal"
    assert draft.get("modeling_paradigm") == "causal"
    assert draft.get("preferred_template_id") == "dragonnet_v1"


def test_invalid_paradigm_rejected(project_env):
    pid = "proj_bad_paradigm01"
    (project_env / "projects" / pid).mkdir(parents=True)
    with pytest.raises(ValueError, match="invalid model_paradigm"):
        analyze_business_intent(
            pid,
            model_paradigm="unknown",
            task_family="classification",
            business_goal_text="test",
        )
# AI Generated End
