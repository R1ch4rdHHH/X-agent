# AI Generated Start
import json

from xagent.shared.llm_trace import append_llm_trace, list_llm_traces
from xagent.web.ui_state import clear_pending_task, get_pending_task, set_pending_task


def test_llm_trace_roundtrip(project_env):
    pid = "proj_trace_test01"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    append_llm_trace(
        pid,
        module="m1",
        label="task_spec",
        messages=[{"role": "user", "content": "hello"}],
        response='{"ok": true}',
    )
    traces = list_llm_traces(pid, tail=5)
    assert len(traces) == 1
    assert traces[0]["module"] == "m1"
    assert "hello" in traces[0]["prompt_summary"]


def test_pending_task(project_env, monkeypatch):
    pid = "proj_pending001"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    monkeypatch.setattr(
        "xagent.web.ui_state._active_experiments",
        lambda _p: 0,
    )
    set_pending_task(pid, "advance", label="推进", phase="llm")
    pending = get_pending_task(pid)
    assert pending["type"] == "advance"
    assert pending["phase"] == "llm"
    clear_pending_task(pid)
    assert get_pending_task(pid) is None
# AI Generated End
