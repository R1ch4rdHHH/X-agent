# AI Generated Start
"""Stale create_session pending task reconciliation."""

import json

from xagent.m1_task.task_spec import write_task_spec
from xagent.shared.llm_progress import set_llm_activity
from xagent.web.ui_state import clear_pending_task, reconcile_pending_task, set_pending_task


def test_reconcile_stale_create_session_when_spec_exists(project_env, monkeypatch):
    pid = "proj_stale_create"
    root = project_env / "projects" / pid
    root.mkdir(parents=True, exist_ok=True)
    write_task_spec(pid, {"project_id": pid, "version": 1, "task_type": "binary_classification"})
    set_pending_task(pid, "create_session", phase="llm", label="LLM 生成 Task Spec 中…")
    set_llm_activity(pid, module="m1", label="task_spec")
    doc = json.loads((root / "ui_state.json").read_text(encoding="utf-8"))
    doc["pending_task"]["started_at"] = "2020-01-01T00:00:00Z"
    (root / "ui_state.json").write_text(json.dumps(doc), encoding="utf-8")

    assert reconcile_pending_task(pid) is None
    assert not (root / "ui_state.json").exists() or "pending_task" not in json.loads(
        (root / "ui_state.json").read_text(encoding="utf-8")
    )

# AI Generated End
