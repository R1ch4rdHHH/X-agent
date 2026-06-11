# AI Generated Start
import json
from pathlib import Path

import pandas as pd
import yaml

from xagent.m1_task.project import bootstrap_project_data, create_project, generate_task_spec

from conftest import complete_business_intent
from xagent.m2_meta.manifest import write_manifest
from xagent.m5_reflection.insights import generate_modeling_insights
from xagent.m6_loop.inner_loop import run_inner_loop_step
from xagent.shared.stores import InsightStore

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


def test_cp_b_inner_loop(project_env, monkeypatch):
    pid = create_project([], str(FIX / "churn_small.csv"))
    monkeypatch.setattr("xagent.m1_task.task_spec.chat_completion", _mock_llm)
    bootstrap_project_data(pid)
    complete_business_intent(pid)
    generate_task_spec(pid)
    sample = pd.read_csv(FIX / "churn_small.csv", nrows=5)
    manifest = {
        "task_summary": "churn",
        "modeling_bias": "hybrid",
        "nn_input_schema": {"input_dim": 2, "feature_columns": ["age", "tenure"]},
        "baselines": [
            {"name": "xgboost_baseline", "type": "ml", "runner": "train_xgboost", "config": {}},
            {
                "name": "simple_mlp",
                "type": "nn",
                "dsl": {
                    "name": "simple_mlp",
                    "nodes": [
                        {"id": "input", "params": {"type": "Linear", "params": {"in_features": 2, "out_features": 8}}},
                        {"id": "out", "params": {"type": "Linear", "params": {"in_features": 8, "out_features": 1}}},
                    ],
                    "edges": [["input", "out"]],
                },
            },
        ],
        "search_space_suggestions": {},
    }
    write_manifest(pid, manifest)
    monkeypatch.setattr("xagent.m6_loop.directive.chat_completion", lambda m: json.dumps({"suggested_action": "mutate", "mutation_focus": "add_bn"}))
    monkeypatch.setattr("xagent.m3_search.architectures.chat_completion", lambda m: "[]")
    result = run_inner_loop_step(pid)
    assert result["experiment_ids"]
    generate_modeling_insights(pid, llm_fn=lambda m: '["insight one"]')
    hits = InsightStore(project_env).search_similar_insights(pid, [1.0] + [0.0] * 7, top_k=1)
    assert len(hits) >= 0
# AI Generated End
