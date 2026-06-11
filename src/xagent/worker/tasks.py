# AI Generated Start
"""Celery tasks for X-Agent background execution."""

from __future__ import annotations

from dataclasses import asdict

from xagent.m6_loop.agent_loop import run_until_budget
from xagent.m6_loop.directive import SearchBudgetExhausted
from xagent.web.event_store import record_action_event
from xagent.web.job_records import update_job_record
from xagent.web.ui_state import clear_pending_task, set_loop_phase
from xagent.worker.celery_app import celery_app


@celery_app.task(bind=True, name="xagent.run_agent_loop")
def run_agent_loop_task(self, project_id: str, max_rounds: int, xagent_job_id: str) -> dict:
    update_job_record(
        project_id,
        xagent_job_id,
        status="running",
        celery_task_id=self.request.id,
        worker_hostname=getattr(self.request, "hostname", ""),
    )
    record_action_event(
        project_id,
        "auto_search",
        status="running",
        section="search",
        message="Celery Worker 已领取自动搜索任务",
        detail={"job_id": xagent_job_id, "celery_task_id": self.request.id},
    )

    def phase_cb(phase: str, label: str) -> None:
        set_loop_phase(project_id, phase, label)
        update_job_record(project_id, xagent_job_id, status="running", phase=phase, label=label)

    def should_cancel() -> bool:
        # Celery revoke with terminate may interrupt the worker; cooperative cancel is represented
        # by the persisted cancelling state when terminate is unavailable.
        from xagent.web.job_records import read_job_record

        rec = read_job_record(project_id, xagent_job_id) or {}
        return str(rec.get("status") or "") == "cancelling"

    final_row: dict | None = None
    try:
        results = run_until_budget(
            project_id,
            max_rounds=max_rounds,
            phase_callback=phase_cb,
            should_cancel=should_cancel,
            job_id=xagent_job_id,
        )
        final_row = update_job_record(
            project_id,
            xagent_job_id,
            status="cancelled" if should_cancel() else "completed",
            rounds=[asdict(r) for r in results],
        )
        record_action_event(
            project_id,
            "auto_search",
            status=final_row["status"],
            section="search",
            message=f"自动搜索{('已取消' if final_row['status'] == 'cancelled' else '已完成')}（{len(results)} 轮）",
            detail={"job_id": xagent_job_id, "rounds": len(results)},
        )
        return final_row
    except SearchBudgetExhausted as exc:
        final_row = update_job_record(project_id, xagent_job_id, status="completed", note=str(exc))
        record_action_event(
            project_id,
            "auto_search",
            status="completed",
            section="search",
            message=str(exc),
            detail={"job_id": xagent_job_id},
        )
        return final_row
    except Exception as exc:
        final_row = update_job_record(project_id, xagent_job_id, status="failed", error=str(exc))
        record_action_event(
            project_id,
            "auto_search",
            status="failed",
            section="search",
            message=f"自动搜索失败：{exc}",
            detail={"job_id": xagent_job_id},
        )
        raise
    finally:
        clear_pending_task(project_id)
        if final_row and str(final_row.get("status") or "") == "completed":
            from xagent.m5_reflection.search_summary import maybe_generate_search_summary_after_search

            maybe_generate_search_summary_after_search(project_id)


# AI Generated End
