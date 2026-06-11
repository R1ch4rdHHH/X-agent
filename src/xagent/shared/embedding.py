# AI Generated Start
"""Text embeddings for M5a/M6c (deterministic fallback; optional HF in gpt1)."""

from __future__ import annotations

import hashlib
from typing import Any

from xagent.shared.config import load_config


def _dimension(config: dict[str, Any] | None = None) -> int:
    return int((config or load_config()).get("embedding", {}).get("dimension", 384))


def embed_text(text: str, dimension: int | None = None, config: dict | None = None) -> list[float]:
    """Hash-based embedding for MVP/tests; stable given text + dimension."""
    dim = dimension or _dimension(config)
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    vec: list[float] = []
    for i in range(dim):
        b = digest[i % len(digest)]
        vec.append((b / 127.5) - 1.0)
    norm = sum(x * x for x in vec) ** 0.5 or 1.0
    return [x / norm for x in vec]
# AI Generated End
