# AI Generated Start
from __future__ import annotations

from pathlib import Path

import yaml

from xagent.m1_task.task_spec import write_task_spec
from xagent.m2_meta.manifest import write_manifest
from xagent.m5_reflection.review_chat import apply_review_draft, ensure_review_session, save_review_session
from xagent.m11_workflow.engine import transition
from xagent.shared.types import ProjectState


def test_apply_review_syncs_manifest_input_dim(project_env, monkeypatch):
    monkeypatch.setattr("xagent.m1_task.task_spec._llm_settings", lambda *a, **k: {"api_key": ""})
    pid = "proj_review_sync_01"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    (root / "uploads").mkdir()
    # 4 numeric features + target
    (root / "uploads" / "raw.csv").write_text(
        "a,b,c,d,target\n1,2,3,4,0\n2,3,4,5,1\n", encoding="utf-8"
    )
    write_task_spec(
        pid,
        {
            "version": 1,
            "project_id": pid,
            "task_type": "binary_classification",
            "data": {"dataset_path": "uploads/raw.csv", "target_column": "target"},
            "constraints": {"forbidden_features": ["c", "d"]},
            "primary_metric": "custom_cost",
            "cost_function_definition": "0",
        },
    )
    transition(pid, ProjectState.BASELINING, "test")
    # Stale manifest says input_dim=2 and DSL in_features=2
    write_manifest(
        pid,
        {
            "task_summary": "x",
            "modeling_bias": "hybrid",
            "nn_input_schema": {"input_dim": 2, "feature_columns": ["a", "b"]},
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
        },
    )
    # Review draft lifts forbidden_features => should become 4 input features
    session = ensure_review_session(pid)
    session["draft"]["task_spec_delta"] = {"constraints": {"forbidden_features": []}}
    save_review_session(pid, session)
    apply_review_draft(pid)
    mpath = root / "initial_search_manifest.yaml"
    m = yaml.safe_load(mpath.read_text(encoding="utf-8"))
    assert int(m["nn_input_schema"]["input_dim"]) == 4
    nn = next(b for b in m["baselines"] if b.get("type") == "nn")
    entry = next(n for n in nn["dsl"]["nodes"] if n["params"]["type"] == "Linear")
    assert int(entry["params"]["params"]["in_features"]) == 4

# AI Generated End
