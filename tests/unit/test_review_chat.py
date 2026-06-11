# AI Generated Start
import importlib.util
import json
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2] / "src" / "xagent" / "m5_reflection" / "review_chat.py"
_spec = importlib.util.spec_from_file_location("xagent_review_chat", _ROOT)
_rc = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_rc)


def test_review_chat_turn_updates_draft(project_env, monkeypatch):
    pid = "proj_review01"
    root = project_env / "projects" / pid
    root.mkdir(parents=True)
    (root / "task_spec.yaml").write_text(
        "version: 1\ntask_type: binary_classification\ndata:\n  target_column: y\n",
        encoding="utf-8",
    )

    def _mock_llm(_messages):
        return json.dumps(
            {
                "reply": "建议将学习率调低。",
                "draft_update": {
                    "search_guidance": {"hyperparams": {"learning_rate": 0.0005}, "mutation_focus": "deeper"},
                    "append_summary": "降低学习率",
                },
            }
        )

    _rc.save_review_session(
        pid,
        {
            "messages": [{"role": "assistant", "content": "开始审查", "ts": "t"}],
            "draft": {"task_spec_delta": {}, "search_guidance": {}, "notes": ""},
            "challenge_report": {"challenges": []},
        },
    )
    monkeypatch.setattr("xagent.m1_task.task_spec.revise_task_spec", lambda pid, delta, **k: {"version": 2, **delta})

    out = _rc.review_chat_turn(pid, "下一轮用更小学习率", llm_fn=_mock_llm)
    assert "学习率" in out["reply"]
    assert out["draft"]["search_guidance"]["hyperparams"]["learning_rate"] == 0.0005

    applied = _rc.apply_review_draft(pid)
    assert applied["search_guidance"] is True
    guidance = json.loads((root / "review_search_guidance.json").read_text(encoding="utf-8"))
    assert guidance["hyperparams"]["learning_rate"] == 0.0005
# AI Generated End
