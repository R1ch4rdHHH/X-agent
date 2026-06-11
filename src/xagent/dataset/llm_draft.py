# AI Generated Start
"""P3: LLM draft dataset contract and optional custom loader code."""

from __future__ import annotations

from typing import Any

from xagent.shared.llm_coding.recipes_synth import (
    RECIPE_CUSTOM_LOADER,
    RECIPE_DATASET_CONTRACT,
    build_custom_loader_context,
    build_dataset_contract_context,
)
from xagent.shared.llm_coding.service import get_llm_coding_service


def draft_contract_with_llm(
    project_id: str,
    *,
    user_note: str = "",
    llm_fn=None,
) -> dict[str, Any]:
    ctx = build_dataset_contract_context(project_id, user_note=user_note)
    result = get_llm_coding_service().synth(RECIPE_DATASET_CONTRACT, ctx, llm_fn=llm_fn)
    if result.ok and isinstance(result.data, dict):
        return result.data
    from xagent.dataset.contract import default_contract_from_layout
    from xagent.dataset.profile.scan import load_layout

    layout = load_layout(project_id) or {}
    fallback = default_contract_from_layout(project_id, layout)
    return {
        "draft": fallback,
        "task_hints": {},
        "risks": [result.error or "LLM draft failed, using default contract"],
        "raw_llm": {},
    }


def generate_custom_loader_code(
    project_id: str,
    contract: dict[str, Any],
    *,
    llm_fn=None,
) -> str:
    ctx = build_custom_loader_context(project_id, contract)
    result = get_llm_coding_service().synth(RECIPE_CUSTOM_LOADER, ctx, llm_fn=llm_fn)
    if not result.ok:
        raise ValueError(result.error or "custom loader synth failed")
    return str(result.data)

# AI Generated End
