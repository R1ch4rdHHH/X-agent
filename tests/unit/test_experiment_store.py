# AI Generated Start
from xagent.shared.stores import ExperimentStore


def test_append_and_best(project_env):
    store = ExperimentStore(project_env)
    pid = "proj_exp01"
    e1 = store.append_experiment(pid, {"status": "succeeded", "primary_score": 0.7})
    store.append_experiment(pid, {"status": "succeeded", "primary_score": 0.9})
    df = store.get_experiments(pid)
    assert len(df) == 2
    best = store.get_best_experiment(pid)
    assert best["experiment_id"] in (e1, df.iloc[1]["experiment_id"])
    assert float(best["primary_score"]) == 0.9


def test_m6a_rebuild(project_env):
    store = ExperimentStore(project_env)
    pid = "proj_m6a"
    store.append_experiment(pid, {"status": "succeeded", "primary_score": 0.5})
    store.append_experiment(pid, {"status": "failed_error"})
    st = store.rebuild_m6a_state(pid, budget_total=10)
    assert st["budget_used"] == 2
    assert "failed_error" in st["failed_experiments"]
# AI Generated End
