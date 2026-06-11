# AI Generated Start
import json
from pathlib import Path

from xagent.m1_task.project import bootstrap_project_data, create_project, generate_task_spec

from conftest import complete_business_intent
from xagent.m1_task.task_spec import infer_task_spec, write_task_spec

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "data"


def _mock_llm(_messages):
    return json.dumps(
        {
            "task_type": "binary_classification",
            "target_column": "churn",
            "primary_metric": "custom_cost",
            "cost_function_definition": "1+1",
            "constraints": {"forbidden_features": ["customer_id"]},
        }
    )


def test_cp_a_pipeline(project_env):
    pid = create_project([], str(FIX / "churn_small.csv"))
    bootstrap_project_data(pid)
    complete_business_intent(pid)
    spec = generate_task_spec(pid)
    assert spec["data"]["target_column"] == "churn"
    assert spec["training_loss"]["kind"] == "bce"
    assert spec["training_loss"].get("pos_weight") == "auto"
    path = project_env / "projects" / pid / "task_spec.yaml"
    assert path.exists()


def test_infer_with_mock(project_env):
    diag = {"row_count": 10, "suggested_target": "churn", "leakage_risks": []}
    intent = {"business_goal": "test", "cost_matrix": {}, "constraints": []}
    spec = infer_task_spec(intent, diag, project_id="p1", dataset_rel="u/x.csv", llm_fn=_mock_llm)
    assert spec["constraints"]["forbidden_features"] == ["customer_id"]
    write_task_spec("p1", spec)
    assert (project_env / "projects" / "p1" / "task_spec.yaml").exists()
# AI Generated End
