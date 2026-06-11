# AI Generated Start
"""Normalize LLM YAML/Markdown outputs before parsing."""

from __future__ import annotations

import re


def strip_markdown_code_fence(text: str) -> str:
    """Remove ```yaml / ``` wrappers often added by chat models."""
    s = (text or "").strip()
    if not s.startswith("```"):
        return s
    s = re.sub(r"^```(?:yaml|yml|json)?\s*", "", s, count=1, flags=re.IGNORECASE)
    s = re.sub(r"\s*```\s*$", "", s)
    return s.strip()
# AI Generated End
