# AI Generated Start
from dataclasses import dataclass

from xagent.m6_loop.agent_loop import run_until_budget


@dataclass
class _RoundResult:
    round_id: int
    proposal_brief: str = "p"
    round_summary: str = "s"
    experiment_ids: list[str] = None

    def __post_init__(self):
        if self.experiment_ids is None:
            self.experiment_ids = [f"exp-{self.round_id}"]


def test_single_round_opens_human_checkpoint(monkeypatch):
    calls = {"pause": 0, "open": 0}
    monkeypatch.setattr("xagent.m6_loop.agent_loop.load_config", lambda: {"search": {"stagnation_rounds": 10}})
    monkeypatch.setattr("xagent.m6_loop.agent_loop.run_one_round", lambda *a, **k: _RoundResult(1))
    monkeypatch.setattr("xagent.m11_workflow.engine.should_task_review", lambda _pid: False)
    monkeypatch.setattr("xagent.m6_loop.loop_state.get_stagnation_rounds", lambda _pid: 0)
    monkeypatch.setattr(
        "xagent.web.round_review.maybe_pause_after_round",
        lambda *a, **k: calls.__setitem__("pause", calls["pause"] + 1) or True,
    )
    monkeypatch.setattr(
        "xagent.web.round_review.open_round_review_checkpoint",
        lambda *a, **k: calls.__setitem__("open", calls["open"] + 1),
    )
    monkeypatch.setattr("xagent.web.round_review.clear_round_review_checkpoint", lambda *_a, **_k: None)

    out = run_until_budget("p1", max_rounds=1)

    assert len(out) == 1
    assert calls["pause"] == 1
    assert calls["open"] == 0


def test_multi_round_only_opens_final_checkpoint(monkeypatch):
    seq = iter([_RoundResult(1), _RoundResult(2), _RoundResult(3), _RoundResult(4), _RoundResult(5)])
    calls = {"pause": 0, "open": 0, "clear": 0}
    monkeypatch.setattr("xagent.m6_loop.agent_loop.load_config", lambda: {"search": {"stagnation_rounds": 10}})
    monkeypatch.setattr("xagent.m6_loop.agent_loop.run_one_round", lambda *a, **k: next(seq))
    monkeypatch.setattr("xagent.m11_workflow.engine.should_task_review", lambda _pid: False)
    monkeypatch.setattr("xagent.m6_loop.loop_state.get_stagnation_rounds", lambda _pid: 0)
    monkeypatch.setattr(
        "xagent.web.round_review.maybe_pause_after_round",
        lambda *a, **k: calls.__setitem__("pause", calls["pause"] + 1) or True,
    )
    monkeypatch.setattr(
        "xagent.web.round_review.open_round_review_checkpoint",
        lambda *a, **k: calls.__setitem__("open", calls["open"] + 1),
    )
    monkeypatch.setattr(
        "xagent.web.round_review.clear_round_review_checkpoint",
        lambda *_a, **_k: calls.__setitem__("clear", calls["clear"] + 1),
    )

    out = run_until_budget("p2", max_rounds=5)

    assert len(out) == 5
    assert calls["pause"] == 0
    assert calls["open"] == 1
    assert calls["clear"] == 5

# AI Generated End
