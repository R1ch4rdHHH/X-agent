# AI Generated Start
"""Inner search loop — delegates to Agent Loop (one Search Round)."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Callable

def run_inner_loop_step(
    project_id: str,
    *,
    llm_fn: Callable[..., str] | None = None,
    skip_gpu_check: bool | None = None,
    wait_for_training: bool = True,
    phase_callback: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    from xagent.m6_loop.agent_loop import run_one_round

    result = run_one_round(
        project_id,
        wait_for_training=wait_for_training,
        llm_fn=llm_fn,
        skip_gpu_check=skip_gpu_check,
        phase_callback=phase_callback,
    )
    return {
        "round_id": result.round_id,
        "directive_id": result.directive_id,
        "action": result.action,
        "proposal_brief": result.proposal_brief,
        "experiment_ids": result.experiment_ids,
        "parent_experiment_id": result.parent_experiment_id,
        "round_summary": result.round_summary,
        "insight_ids": result.insight_ids,
        "loop": asdict(result),
    }
# AI Generated End
