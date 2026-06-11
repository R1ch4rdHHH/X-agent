# AI Generated Start
"""Dataclasses for LLM coding pipelines."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass
class SynthContext:
    """Inputs for a one-shot structured generation."""

    name: str  # recipe id, e.g. architecture_dsl
    project_id: str | None = None
    module: str = "llm_coding"
    label: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    parse_retries: int = 1


@dataclass
class SynthResult:
    ok: bool
    data: Any = None
    artifacts: list[str] = field(default_factory=list)
    error: str | None = None
    llm_raw: str | None = None


@dataclass
class RepairPolicy:
    enabled: bool = True
    max_attempts: int = 3
    editable_paths: frozenset[str] = frozenset({"model.py"})


@dataclass
class RepairContext:
    bundle_dir: str | Path
    task_spec: dict[str, Any]
    project_id: str | None = None
    last_error: str = ""
    attempt: int = 1
    extra: dict[str, Any] = field(default_factory=dict)


LlmFn = Callable[..., str]
MessagesFn = Callable[[RepairContext | SynthContext], list[dict[str, str]]]
# AI Generated End
