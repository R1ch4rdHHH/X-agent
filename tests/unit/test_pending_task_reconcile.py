# AI Generated Start
from xagent.m11_workflow.engine import transition
from xagent.m2_meta.manifest import default_baselines, write_manifest
from xagent.shared.stores import ExperimentStore
from xagent.shared.types import ProjectState
from xagent.web.ui_state import get_pending_task, reconcile_pending_task, set_pending_task


def test_reconcile_clears_stale_baselining_pending(project_env, monkeypatch):
    pid = "proj_pending_rec01"
    (project_env / "projects" / pid).mkdir(parents=True, exist_ok=True)
    write_manifest(
        pid,
        {
            "task_summary": "test",
            "modeling_bias": "hybrid",
            "nn_input_schema": {
                "input_dim": 2,
                "feature_columns": ["a"],
                "encoding_notes": "",
                "input_dim_rationale": "test",
            },
            "baselines": default_baselines(2),
            "search_space_suggestions": {},
            "risks": [],
        },
    )
    transition(pid, ProjectState.BASELINING, "test")
    set_pending_task(pid, "baselining", phase="baselining", label="基线实验进行中…")
    store = ExperimentStore()
    for i, runner in enumerate(("ml", "nn")):
        store.append_experiment(
            pid,
            {
                "experiment_id": f"e{i}",
                "runner_type": runner,
                "status": "succeeded",
                "params_json": {
                    "is_baseline": True,
                    "baseline_name": (
                        "xgboost_baseline"
                        if runner == "ml"
                        else "zoo_mlp_classifier_v1"
                    ),
                },
            },
        )
    monkeypatch.setattr("xagent.web.ui_state._maybe_advance_after_baselines", lambda _p: None)
    pending = reconcile_pending_task(pid)
    assert pending is None
    assert get_pending_task(pid) is None
# AI Generated End
