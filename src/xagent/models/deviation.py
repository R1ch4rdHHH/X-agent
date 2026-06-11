# AI Generated Start
"""Deviation budget from config — on_exceed defaults to reject."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from xagent.models.model_config import DeviationLevel
from xagent.shared.config import load_config

OnExceed = Literal["reject", "fallback_fast", "human_review_flag"]


@dataclass
class DeviationBudget:
    max_lines_model_py: int
    max_lines_train_hooks: int
    max_level: DeviationLevel
    require_rationale: bool
    on_exceed: OnExceed


def _stage_cfg(stage: str) -> dict[str, Any]:
    cfg = load_config().get("model_coding") or {}
    base = dict(cfg.get("deviation") or {})
    stage_over = dict((cfg.get(stage) or {}).get("deviation") or {})
    merged = {**base, **stage_over}
    return merged


def deviation_budget(*, baseline: bool = False) -> DeviationBudget:
    stage = "baseline" if baseline else "search"
    d = _stage_cfg(stage)
    return DeviationBudget(
        max_lines_model_py=int(d.get("max_lines_model_py", 60 if baseline else 120)),
        max_lines_train_hooks=int(d.get("max_lines_train_hooks", 40 if baseline else 80)),
        max_level=str(d.get("max_level", "patch" if baseline else "partial_train")),  # type: ignore[arg-type]
        require_rationale=bool(d.get("require_rationale", True)),
        on_exceed=str(d.get("on_exceed", "reject")),  # type: ignore[arg-type]
    )


class DeviationExceeded(Exception):
    def __init__(self, message: str, *, on_exceed: str = "reject") -> None:
        super().__init__(message)
        self.on_exceed = on_exceed


def check_deviation_budget(
    *,
    lines_model: int,
    lines_train: int,
    level: DeviationLevel,
    rationale: str,
    baseline: bool = False,
) -> None:
    budget = deviation_budget(baseline=baseline)
    reasons: list[str] = []
    if lines_model > budget.max_lines_model_py:
        reasons.append(f"model.py 变更 {lines_model} 行 > 上限 {budget.max_lines_model_py}")
    if lines_train > budget.max_lines_train_hooks:
        reasons.append(f"train hooks 变更 {lines_train} 行 > 上限 {budget.max_lines_train_hooks}")
    level_order = ["none", "patch", "partial_train", "full_train", "rewrite_model"]
    if level_order.index(level) > level_order.index(budget.max_level):
        reasons.append(f"偏离级别 {level} > 允许 {budget.max_level}")
    if budget.require_rationale and level != "none" and not (rationale or "").strip():
        reasons.append("缺少 deviation.rationale")
    if reasons:
        raise DeviationExceeded("; ".join(reasons), on_exceed=budget.on_exceed)


def resolve_channel(model_config: Any, *, baseline: bool = False) -> str:
    ch = str(getattr(model_config, "channel", None) or "auto")
    if ch != "auto":
        return ch
    use = str(getattr(model_config, "use_starter", "config_only"))
    if use in ("llm_patch", "llm_rewrite"):
        return "code"
    brief = str(getattr(model_config, "coding_brief", "") or "")
    if brief.strip():
        return "code"
    cfg = load_config().get("model_coding") or {}
    stage = cfg.get("baseline" if baseline else "search") or {}
    if baseline and not bool(stage.get("allow_code_channel", True)):
        return "fast"
    return str(stage.get("channel_default", "fast" if baseline else "auto"))
# AI Generated End
