# AI Generated Start
"""Thin wrapper over shared llm_client for coding pipelines."""

from __future__ import annotations

from typing import Any

from xagent.shared.llm_coding.types import LlmFn
from xagent.shared.llm_client import chat_completion


class LlmInvoke:
    def call(
        self,
        messages: list[dict[str, str]],
        *,
        project_id: str | None = None,
        module: str | None = None,
        label: str | None = None,
        llm_fn: LlmFn | None = None,
    ) -> str:
        if llm_fn is not None:
            return llm_fn(messages)
        return chat_completion(
            messages,
            project_id=project_id,
            module=module,
            label=label,
        )
# AI Generated End
