# AI Generated Start
"""Round-review checkpoint between search rounds."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from xagent.shared.types import ProjectState
from xagent.web.ui_state import get_ui_state, set_pending_task


def _load_round_review():
    root = Path(__file__).resolve().parents[2] / "src" / "xagent" / "web" / "round_review.py"
    spec = importlib.util.spec_from_file_location("xagent_round_review", root)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_review_allowed_in_searching(project_env, monkeypatch):
    rr = _load_round_review()
    pid = project_env
    monkeypatch.setattr(
        "xagent.m11_workflow.engine.get_project_state",
        lambda _p: ProjectState.SEARCHING,
    )
    monkeypatch.setattr(rr, "_active_experiments", lambda _p: 0)
    rr.assert_review_chat_allowed(pid, ProjectState.SEARCHING)

    monkeypatch.setattr(rr, "_active_experiments", lambda _p: 2)
    with pytest.raises(rr.ReviewAccessError) as exc:
        rr.assert_review_chat_allowed(pid, ProjectState.SEARCHING)
    assert exc.value.status == 409


def test_round_review_ack_unblocks(project_env, monkeypatch):
    rr = _load_round_review()
    pid = project_env
    monkeypatch.setattr(rr, "review_after_each_round_enabled", lambda: True)
    monkeypatch.setattr(
        "xagent.m5_reflection.review_chat.refresh_review_after_round",
        lambda *a, **k: {"messages": []},
    )

    rr.open_round_review_checkpoint(
        pid,
        round_id="r1",
        remaining_rounds=2,
        is_last_round=False,
    )
    assert rr.is_waiting_round_review(pid)

    rr.signal_round_review_continue(pid)
    doc = get_ui_state(pid)
    assert doc.get("round_review", {}).get("acked") is True
# AI Generated End
