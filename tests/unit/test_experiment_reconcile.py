# AI Generated Start
"""Stale running experiment reconciliation."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from xagent.shared.paths import artifact_dir
from xagent.shared.stores import ExperimentStore
from xagent.web.experiment_reconcile import reconcile_stale_experiments


def test_reconcile_stale_running_marks_failed(project_env):
    pid = "proj_stale_test"
    eid = "exp-stale-1"
    store = ExperimentStore()
    store.append_experiment(
        pid,
        {
            "experiment_id": eid,
            "runner_type": "ml",
            "status": "running",
            "params_json": {"is_baseline": True},
        },
    )
    art = artifact_dir(pid, eid)
    art.mkdir(parents=True, exist_ok=True)
    old = (datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    (art / "progress.json").write_text(
        json.dumps({"pct": 0, "message": "启动中…", "updated_at": old}),
        encoding="utf-8",
    )
    (art / "logs.txt").write_text("header only\n", encoding="utf-8")

    n = reconcile_stale_experiments(pid, stale_start_sec=60, stale_running_sec=120)
    assert n == 1
    df = store.get_experiments(pid)
    row = df[df["experiment_id"] == eid].iloc[0]
    assert row["status"] == "failed_error"
# AI Generated End
