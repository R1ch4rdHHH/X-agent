# AI Generated Start
from xagent.web.sessions import list_sessions, write_session_meta


def test_list_sessions_only_with_meta(project_env):
    lake = project_env
    root = lake / "projects"
    root.mkdir(parents=True, exist_ok=True)

    with_meta = root / "proj_withmeta111"
    with_meta.mkdir()
    write_session_meta("proj_withmeta111", dataset_name="Real", source="datasource_file")

    orphan = root / "proj_orphan22222"
    orphan.mkdir()
    (orphan / "uploads").mkdir()

    out = list_sessions()
    ids = [s["session_id"] for s in out["active"] + out["completed"]]
    assert "proj_withmeta111" in ids
    assert "proj_orphan22222" not in ids


def test_list_sessions_survives_bad_experiment_scores(project_env, monkeypatch):
    import pandas as pd

    from xagent.shared.stores.experiment_store import ExperimentStore

    pid = "proj_list_bad_score"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    write_session_meta(pid, dataset_name="bad.csv", source="upload")
    store = ExperimentStore(base_path=project_env)
    store.append_experiment(
        pid,
        {
            "experiment_id": "exp_bad_1",
            "status": "succeeded",
            "primary_score": "not-a-number",
            "runner_type": "nn",
        },
    )
    out = list_sessions()
    ids = [s["session_id"] for s in out["active"] + out["completed"]]
    assert pid in ids
# AI Generated End
