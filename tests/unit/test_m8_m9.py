# AI Generated Start
import json
from pathlib import Path

import pytest

from xagent.m1_task.project import create_project
from xagent.m1_task.task_spec import write_task_spec
from xagent.m2_meta.manifest import write_manifest
from xagent.m4_codegen.compile import compile_and_validate
from xagent.m7_dispatch.runner import enqueue_and_run
from xagent.m9_registry.registry import register_model
from xagent.shared.dsl_models import ArchitectureDSL
from xagent.shared.stores import ExperimentStore

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "data"


def _spec(pid: str) -> dict:
    return {
        "version": 1,
        "project_id": pid,
        "task_type": "binary_classification",
        "data": {"dataset_path": "uploads/raw.csv", "target_column": "churn", "positive_label": 1},
        "primary_metric": "custom_cost",
        "cost_function_definition": "fp*5+fn*2000",
        "test_size": 0.2,
        "random_seed": 42,
        "constraints": {"forbidden_features": ["customer_id"]},
    }


def _mlp(dim: int = 2) -> ArchitectureDSL:
    return ArchitectureDSL.model_validate(
        {
            "name": "real_mlp",
            "nodes": [
                {"id": "input", "params": {"type": "Linear", "params": {"in_features": dim, "out_features": 8}}},
                {"id": "relu1", "params": {"type": "ReLU", "params": {}}},
                {"id": "out", "params": {"type": "Linear", "params": {"in_features": 8, "out_features": 1}}},
            ],
            "edges": [["input", "relu1"], ["relu1", "out"]],
        }
    )


@pytest.mark.slow
def test_cp_c_real_nn_train(project_env, monkeypatch):
    monkeypatch.setenv("XAGENT_SKIP_GPU_CHECK", "1")
    cfg_fn = lambda *a, **k: {
        "storage": {
            "data_lake_path": str(project_env),
            "model_registry_path": str(project_env.parent / "registry"),
        },
        "execution": {
            "use_mock_executor": False,
            "sandbox_type": "python",
            "max_task_timeout_seconds": 180,
            "conda_env_name": "gpt1",
        },
        "embedding": {"dimension": 8},
        "search": {"budget_total": 50},
    }
    monkeypatch.setattr("xagent.shared.config.load_config", cfg_fn)
    monkeypatch.setattr("xagent.shared.config.get_data_lake_path", lambda *a, **k: project_env)
    monkeypatch.setattr("xagent.shared.paths.get_data_lake_path", lambda *a, **k: project_env)
    monkeypatch.setattr("xagent.m7_dispatch.runner.load_config", cfg_fn)
    monkeypatch.setattr("xagent.m8_sandbox.executor.load_config", cfg_fn)
    monkeypatch.setattr("xagent.m9_registry.registry.load_config", cfg_fn)

    pid = create_project([], str(FIX / "churn_small.csv"))
    write_task_spec(pid, _spec(pid))
    write_manifest(
        pid,
        {
            "baselines": [],
            "nn_input_schema": {"input_dim": 2},
            "search_space_suggestions": {},
        },
    )
    dsl = _mlp(2)
    from xagent.shared.paths import project_dir

    bundle = project_dir(pid) / "code_bundle" / "real_mlp"
    compile_and_validate(dsl, _spec(pid), str(bundle), skip_dry_run=False)
    eid, art = enqueue_and_run(
        pid,
        runner_type="nn",
        code_bundle_path=str(bundle),
        skip_gpu_check=True,
    )
    assert art.status == "succeeded"
    assert (project_env / "projects" / pid / "artifacts" / eid / "model_bundle" / "requirements.txt").exists()
    reg = register_model(eid, project_id=pid)
    assert reg.exists()
    assert (project_env / "projects" / pid / "artifacts" / eid / "model.pt").exists()
    df = ExperimentStore(project_env).get_experiments(pid)
    if not df.empty:
        hit = df[df["experiment_id"].astype(str) == str(eid)]
        if not hit.empty:
            assert hit.iloc[0]["status"] == "succeeded"
# AI Generated End
