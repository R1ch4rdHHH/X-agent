# AI Generated Start
"""JSON sanitization for experiment snapshots."""

import json

import pandas as pd

from xagent.shared.json_util import dumps_json, sanitize_for_json
from xagent.shared.stores import ExperimentStore


def test_sanitize_timestamp_in_snapshot(project_env):
    pid = "proj_json_ts01"
    store = ExperimentStore()
    store.append_experiment(
        pid,
        {
            "experiment_id": "e1",
            "runner_type": "ml",
            "status": "succeeded",
            "primary_score": 1.0,
        },
    )
    snap = store.rebuild_m6a_state(pid, budget_total=50)
    dumps_json(snap)
    assert snap["experiments"]
    assert isinstance(snap["experiments"][0]["created_at"], str)


def test_directive_query_no_timestamp_error(project_env, monkeypatch):
    monkeypatch.setattr(
        "xagent.m6_loop.directive.chat_completion",
        lambda m: '{"suggested_action":"mutate","reasoning":"t","count":1,"strategy":"mlp","proposal_brief":"test"}',
    )
    pid = "proj_json_ts02"
    store = ExperimentStore()
    store.append_experiment(
        pid,
        {"experiment_id": "e1", "runner_type": "nn", "status": "succeeded", "primary_score": 0.5},
    )
    from xagent.m6_loop.directive import get_next_directive

    d = get_next_directive(pid)
    assert d.directive_id >= 1
# AI Generated End
