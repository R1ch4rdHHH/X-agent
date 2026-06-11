# AI Generated Start
import json
from pathlib import Path

import pandas as pd
import yaml

from xagent.m1_task.project import bootstrap_project_data, create_project, generate_task_spec

from conftest import complete_business_intent
from xagent.m2_meta.manifest import write_manifest
from xagent.m6_loop.agent_loop import run_one_round
from xagent.m6_loop.search_rounds import list_rounds
from xagent.m5_reflection.insights import reflect_on_round
from xagent.shared.stores import ExperimentStore, InsightStore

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


def test_agent_loop_one_round(project_env, monkeypatch):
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

    store = ExperimentStore(project_env)
    store.append_experiment(
        pid,
        {
            "experiment_id": "seed_exp",
            "runner_type": "nn",
            "status": "succeeded",
            "primary_score": 0.5,
            "dsl_yaml": yaml.safe_dump(manifest["baselines"][1]["dsl"]),
        },
    )

    monkeypatch.setattr(
        "xagent.m6_loop.directive.chat_completion",
        lambda m: json.dumps(
            {
                "suggested_action": "mutate",
                "proposal_brief": "在最佳结构上加 BN",
                "reasoning": "exploit best",
            }
        ),
    )
    monkeypatch.setattr("xagent.m3_search.architectures.chat_completion", lambda m: "[]")
    monkeypatch.setattr(
        "xagent.m5_reflection.insights.chat_completion",
        lambda m: json.dumps(
            {
                "insights": ["BatchNorm 有助于收敛"],
                "round_summary": "第 1 轮完成",
            }
        ),
    )

    result = run_one_round(pid, wait_for_training=True)
    assert result.round_id == 1
    assert result.experiment_ids
    assert result.proposal_brief
    rounds = list_rounds(pid)
    assert len(rounds) == 1
    assert rounds[0]["round_id"] == 1

    hits = InsightStore(project_env).get_insights(pid, top_k=5)
    assert len(hits) >= 1


def test_reflect_on_round_writes_insights(project_env, monkeypatch):
    pid = create_project([], str(FIX / "churn_small.csv"))
    store = ExperimentStore(project_env)
    eid = store.append_experiment(
        pid,
        {"runner_type": "nn", "status": "succeeded", "primary_score": 0.9},
    )
    monkeypatch.setattr(
        "xagent.m5_reflection.insights.chat_completion",
        lambda m: json.dumps({"insights": ["test insight"], "round_summary": "ok"}),
    )
    texts, ids = reflect_on_round(pid, 1, [eid], proposal_brief="test")
    assert texts
    assert ids
# AI Generated End
