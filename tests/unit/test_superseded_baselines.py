# AI Generated Start
"""Superseded duplicate baseline rows should not block workflow."""

from xagent.m11_workflow.engine import transition
from xagent.m2_meta.manifest import default_baselines, write_manifest
from xagent.shared.stores import ExperimentStore
from xagent.shared.types import ProjectState
from xagent.web.experiment_reconcile import reconcile_superseded_baselines
from xagent.web.ui_state import get_pending_task, reconcile_pending_task, set_pending_task


def test_superseded_queued_baseline_cleared(project_env, monkeypatch):
    pid = "proj_supersede01"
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
            "baselines": default_baselines(2, project_id=pid),
            "search_space_suggestions": {},
            "risks": [],
        },
    )
    transition(pid, ProjectState.BASELINING, "test")
    store = ExperimentStore()
    store.append_experiment(
        pid,
        {
            "experiment_id": "exp-ok-ml",
            "runner_type": "ml",
            "status": "succeeded",
            "params_json": {"is_baseline": True, "baseline_name": "xgboost_baseline"},
        },
    )
    store.append_experiment(
        pid,
        {
            "experiment_id": "exp-dup-queued",
            "runner_type": "ml",
            "status": "queued",
            "params_json": {"is_baseline": True, "baseline_name": "xgboost_baseline"},
        },
    )
    store.append_experiment(
        pid,
        {
            "experiment_id": "exp-ok-nn",
            "runner_type": "nn",
            "status": "succeeded",
            "params_json": {
                "is_baseline": True,
                "baseline_name": "zoo_mlp_classifier_v1",
                "template_id": "mlp_classifier_v1",
            },
        },
    )
    set_pending_task(pid, "baselining", phase="baselining")
    monkeypatch.setattr("xagent.web.ui_state._maybe_advance_after_baselines", lambda _p: None)
    n = reconcile_superseded_baselines(pid)
    assert n == 1
    df = store.get_experiments(pid)
    dup = df[df["experiment_id"] == "exp-dup-queued"].iloc[0]
    assert dup["status"] == "failed_error"
    assert reconcile_pending_task(pid) is None
    assert get_pending_task(pid) is None
# AI Generated End
