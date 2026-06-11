# AI Generated Start
"""Facade: synth + repair entry points."""

from __future__ import annotations

import json
from typing import Any

from xagent.shared.llm_coding.invoke import LlmInvoke
from xagent.shared.llm_coding.recipes_synth import SynthRecipe, get_synth_recipe
from xagent.shared.llm_coding.repair import (
    RepairRecipe,
    RepairRunner,
    repair_policy_from_config,
)
from xagent.shared.llm_coding.types import LlmFn, RepairContext, RepairPolicy, SynthContext, SynthResult


class LlmCodingService:
    def __init__(self, invoke: LlmInvoke | None = None) -> None:
        self.invoke = invoke or LlmInvoke()
        self._repair = RepairRunner(self.invoke)

    def synth(
        self,
        recipe: SynthRecipe | str,
        ctx: SynthContext,
        *,
        llm_fn: LlmFn | None = None,
    ) -> SynthResult:
        if isinstance(recipe, str):
            recipe = get_synth_recipe(recipe)
        label = ctx.label or recipe.default_label or recipe.name
        module = ctx.module or recipe.module
        last_error: str | None = None
        llm_raw: str | None = None

        for attempt in range(max(ctx.parse_retries, 0) + 1):
            messages = recipe.build_messages(ctx)
            if attempt > 0 and last_error:
                messages = list(messages) + [
                    {
                        "role": "user",
                        "content": f"解析失败: {last_error}。请严格按格式重新输出。",
                    }
                ]
            try:
                llm_raw = self.invoke.call(
                    messages,
                    project_id=ctx.project_id,
                    module=module,
                    label=label if attempt == 0 else f"{label}_retry_{attempt}",
                    llm_fn=llm_fn,
                )
                parsed = recipe.parse(llm_raw)
            except Exception as exc:
                last_error = str(exc)
                continue

            data = parsed
            if recipe.normalize is not None:
                try:
                    data = recipe.normalize(parsed, ctx)
                except Exception as exc:
                    last_error = str(exc)
                    continue

            if recipe.materialize is not None:
                result = recipe.materialize(data, ctx)
                if not result.ok:
                    last_error = result.error
                    continue
                result.llm_raw = llm_raw
                return result

            return SynthResult(ok=True, data=data, llm_raw=llm_raw)

        return SynthResult(ok=False, error=last_error or "synth failed", llm_raw=llm_raw)

    def repair_until_valid(
        self,
        recipe: RepairRecipe,
        ctx: RepairContext,
        policy: RepairPolicy | None = None,
        *,
        llm_fn: LlmFn | None = None,
    ) -> str:
        return self._repair.repair_until_valid(recipe, ctx, policy, llm_fn=llm_fn)

    def repair_once(
        self,
        recipe: RepairRecipe,
        ctx: RepairContext,
        policy: RepairPolicy | None = None,
        *,
        llm_fn: LlmFn | None = None,
    ) -> bool:
        return self._repair.repair_once(
            recipe, ctx, policy or repair_policy_from_config(), llm_fn=llm_fn
        )


_default_service: LlmCodingService | None = None


def get_llm_coding_service() -> LlmCodingService:
    global _default_service
    if _default_service is None:
        _default_service = LlmCodingService()
    return _default_service
# AI Generated End
