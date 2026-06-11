# AI Generated Start
"""Per-round search review checkpoint — pause between rounds for LLM review chat."""

from __future__ import annotations

import time
from typing import Any

from xagent.shared.config import load_config
from xagent.shared.stores.experiment_store import ExperimentStore
from xagent.shared.types import ProjectState
from xagent.web.ui_state import _load, _save, set_loop_phase, set_pending_task


def review_after_each_round_enabled() -> bool:
    cfg = load_config()
    return bool((cfg.get("search") or {}).get("review_after_each_round", True))


def _active_experiments(project_id: str) -> int:
    df = ExperimentStore().get_experiments(project_id)
    if df.empty:
        return 0
    return int(df["status"].isin(["queued", "running"]).sum())


def get_round_review(project_id: str) -> dict[str, Any] | None:
    doc = _load(project_id)
    rr = doc.get("round_review")
    return dict(rr) if isinstance(rr, dict) and rr.get("waiting") else None


def is_waiting_round_review(project_id: str) -> bool:
    return get_round_review(project_id) is not None


def get_search_block_reason(project_id: str, wf: ProjectState | str) -> str | None:
    """Return user-visible reason when Overview search actions must stay disabled."""
    wf_val = wf.value if isinstance(wf, ProjectState) else str(wf)
    if wf_val == ProjectState.TASK_REVIEW.value:
        return "请先在 Review 完成审查确认，再回到 Overview 运行搜索"
    if is_waiting_round_review(project_id):
        return "请先在 Review 完成本轮审查确认，再回到 Overview 运行搜索"
    return None


def assert_search_allowed(project_id: str, wf: ProjectState) -> None:
    reason = get_search_block_reason(project_id, wf)
    if reason:
        raise ReviewAccessError(409, reason)


def review_allowed_workflow_states() -> frozenset[ProjectState]:
    return frozenset(
        {
            ProjectState.SEARCHING,
            ProjectState.OPTIMIZING,
            ProjectState.TASK_REVIEW,
        }
    )


class ReviewAccessError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        self.status = status
        self.detail = detail
        super().__init__(detail)


def assert_review_chat_allowed(project_id: str, wf: ProjectState) -> None:
    if wf not in review_allowed_workflow_states():
        raise ReviewAccessError(
            400,
            "当前工作流阶段不支持审查对话；请在「内层搜索」或「任务审查」阶段使用",
        )
    active = _active_experiments(project_id)
    if active > 0:
        raise ReviewAccessError(
            409,
            f"仍有 {active} 个训练任务进行中，请等待训练结束后再进行审查沟通",
        )


def open_round_review_checkpoint(
    project_id: str,
    *,
    round_id: str,
    proposal_brief: str = "",
    round_summary: str = "",
    experiment_ids: list[str] | None = None,
    remaining_rounds: int | None = None,
    is_last_round: bool = False,
    job_id: str | None = None,
) -> dict[str, Any]:
    """Mark round complete; UI + background job wait for user to continue."""
    from xagent.m5_reflection.review_chat import refresh_review_after_round
    from xagent.web.sessions import append_session_log

    refresh_review_after_round(
        project_id,
        round_id=round_id,
        proposal_brief=proposal_brief,
        round_summary=round_summary,
        experiment_ids=experiment_ids or [],
        is_last_round=is_last_round,
        remaining_rounds=remaining_rounds,
    )

    doc = _load(project_id)
    doc["round_review"] = {
        "waiting": True,
        "acked": False,
        "round_id": round_id,
        "remaining_rounds": remaining_rounds,
        "is_last_round": is_last_round,
        "job_id": job_id,
    }
    _save(project_id, doc)

    label = "本轮搜索已完成，请审查并调整方向"
    if is_last_round:
        label = "最后一轮搜索已完成，请审查并提交意见"
    elif remaining_rounds is not None and remaining_rounds > 0:
        label = f"本轮已完成，还有 {remaining_rounds} 轮待运行；请先审查并调整"

    set_pending_task(
        project_id,
        "round_review",
        phase="round_review",
        label=label,
        extra={"round_id": round_id, "remaining_rounds": remaining_rounds, "is_last_round": is_last_round},
    )
    set_loop_phase(project_id, "round_review", label)

    append_session_log(
        project_id,
        f"轮次审查检查点：{round_id} · {'最后一轮' if is_last_round else f'剩余 {remaining_rounds} 轮' if remaining_rounds is not None else '单轮'}",
    )
    return doc["round_review"]


def signal_round_review_continue(project_id: str) -> None:
    from xagent.web.sessions import append_session_log

    doc = _load(project_id)
    rr = dict(doc.get("round_review") or {})
    rr["waiting"] = False
    rr["acked"] = True
    doc["round_review"] = rr
    _save(project_id, doc)
    append_session_log(project_id, "用户确认轮次审查，继续搜索")


def clear_round_review_checkpoint(project_id: str) -> None:
    doc = _load(project_id)
    doc.pop("round_review", None)
    _save(project_id, doc)


def wait_for_round_review_continue(
    project_id: str,
    *,
    poll_sec: float = 1.0,
    should_cancel: Any | None = None,
) -> bool:
    """Block until user continues or cancel. Returns False if cancelled."""
    while True:
        if should_cancel and should_cancel():
            return False
        doc = _load(project_id)
        rr = doc.get("round_review") or {}
        if rr.get("acked"):
            return True
        if not rr.get("waiting"):
            return True
        if _active_experiments(project_id) > 0:
            time.sleep(poll_sec)
            continue
        time.sleep(poll_sec)


def maybe_pause_after_round(
    project_id: str,
    round_result: dict[str, Any],
    *,
    max_rounds: int | None,
    rounds_completed: int,
    job_id: str | None = None,
    should_cancel: Any | None = None,
    block: bool = True,
) -> bool:
    """If enabled, open checkpoint; optionally wait (background auto-search only).

    Returns False if user cancelled while blocking.
    """
    if not review_after_each_round_enabled():
        return True
    remaining = None
    is_last = False
    if max_rounds is not None:
        remaining = max(0, max_rounds - rounds_completed)
        is_last = rounds_completed >= max_rounds
    else:
        is_last = True

    open_round_review_checkpoint(
        project_id,
        round_id=str(round_result.get("round_id") or ""),
        proposal_brief=str(round_result.get("proposal_brief") or ""),
        round_summary=str(round_result.get("round_summary") or ""),
        experiment_ids=list(round_result.get("experiment_ids") or []),
        remaining_rounds=remaining,
        is_last_round=is_last,
        job_id=job_id,
    )
    if not block:
        return True

    ok = wait_for_round_review_continue(project_id, should_cancel=should_cancel)
    clear_round_review_checkpoint(project_id)
    from xagent.web.ui_state import clear_pending_task

    if ok:
        clear_pending_task(project_id)
    return ok
# AI Generated End
