# AI Generated Start
"""Baseline progress picks best experiment per manifest entry."""

from xagent.shared.stores import ExperimentStore
from xagent.web.progress import _baseline_progress


def test_baseline_progress_prefers_succeeded_over_failed(project_env):
    pid = "proj_bl_rank01"
    store = ExperimentStore()
    store.append_experiment(
        pid,
        {
            "experiment_id": "exp-fail",
            "runner_type": "ml",
            "status": "failed_error",
            "params_json": {"is_baseline": True, "baseline_name": "xgboost_cost_sensitive"},
        },
    )
    store.append_experiment(
        pid,
        {
            "experiment_id": "exp-ok",
            "runner_type": "ml",
            "status": "succeeded",
            "params_json": {"is_baseline": True, "baseline_name": "xgboost_cost_sensitive"},
        },
    )
    manifest = {
        "baselines": [
            {"name": "xgboost_cost_sensitive", "type": "ml", "runner": "train_xgboost"},
        ]
    }
    df = store.get_experiments(pid)
    bl = _baseline_progress(pid, manifest, df)
    assert bl["done"] == 1
    assert bl["items"][0]["experiment_id"] == "exp-ok"
    assert bl["items"][0]["status"] == "succeeded"
# AI Generated End
