# AI Generated Start
"""model_config v1 — unified IR for Model Zoo v2 (catalog + coding lane)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


Channel = Literal["auto", "fast", "code"]
UseStarter = Literal["as_is", "config_only", "llm_patch", "llm_rewrite"]
DeviationLevel = Literal["none", "patch", "partial_train", "full_train", "rewrite_model"]


class DeviationRecord(BaseModel):
    level: DeviationLevel = "none"
    files_touched: list[str] = Field(default_factory=list)
    lines_changed: int = 0
    rationale: str = ""


class ModelConfig(BaseModel):
    api_version: str = "model_config/v1"
    template_id: str
    channel: Channel = "auto"
    use_starter: UseStarter = "config_only"
    name: str = "unnamed"
    input: dict[str, Any] = Field(default_factory=dict)
    training: dict[str, Any] = Field(default_factory=dict)
    causal: dict[str, Any] = Field(default_factory=dict)
    evaluation: dict[str, Any] = Field(default_factory=dict)
    coding_brief: str = ""
    deviation: DeviationRecord = Field(default_factory=DeviationRecord)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="python")

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> ModelConfig:
        if not data:
            raise ValueError("model_config required")
        d = dict(data)
        dev = d.get("deviation")
        if isinstance(dev, dict):
            d["deviation"] = DeviationRecord.model_validate(dev)
        return cls.model_validate(d)


class EditableManifest(BaseModel):
    template_id: str
    model_py: str = "full"
    train_py: dict[str, list[str]] = Field(
        default_factory=lambda: {"functions": [], "frozen": ["main"]}
    )

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="python")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EditableManifest:
        return cls.model_validate(data)


def merge_model_config(base: ModelConfig, overlay: dict[str, Any] | None) -> ModelConfig:
    if not overlay:
        return base
    merged = base.to_dict()
    for key, val in overlay.items():
        if key == "deviation":
            continue
        if key in ("input", "training", "causal", "evaluation") and isinstance(val, dict):
            merged[key] = {**(merged.get(key) or {}), **val}
        elif val is not None and val != "":
            merged[key] = val
    return ModelConfig.from_dict(merged)


def model_config_from_directive(
    directive: Any,
    *,
    template_id: str,
    name: str,
    input_dim: int,
    out_dim: int = 1,
    task_spec: dict[str, Any] | None = None,
) -> ModelConfig:
    """Build ModelConfig from SearchDirective + task defaults."""
    mc_raw = getattr(directive, "model_config", None) or {}
    if isinstance(mc_raw, dict) and mc_raw.get("template_id"):
        base = ModelConfig.from_dict({**mc_raw, "name": name})
    else:
        base = ModelConfig(
            template_id=template_id,
            name=name,
            input={"dim": input_dim, "out_dim": out_dim},
        )
    brief = getattr(directive, "coding_brief", None) or ""
    if brief and not base.coding_brief:
        base = base.model_copy(update={"coding_brief": str(brief)})
    hp = dict(getattr(directive, "hyperparams", None) or {})
    train_overlay: dict[str, Any] = {}
    for k in ("learning_rate", "batch_size", "epochs", "loss_ref"):
        if k in hp:
            train_overlay[k] = hp[k]
    if train_overlay:
        base = base.model_copy(update={"training": {**base.training, **train_overlay}})
    ts = task_spec or {}
    causal = dict(base.causal)
    tc = ts.get("causal") or {}
    data = ts.get("data") or {}
    if tc.get("treatment_column"):
        causal.setdefault("treatment_column", tc["treatment_column"])
    if tc.get("outcome_column"):
        causal.setdefault("outcome_column", tc["outcome_column"])
    elif data.get("target_column"):
        causal.setdefault("outcome_column", data["target_column"])
    if causal:
        base = base.model_copy(update={"causal": causal})
    ev = dict(base.evaluation)
    if ts.get("primary_metric"):
        ev.setdefault("primary_metric", ts["primary_metric"])
    if ev:
        base = base.model_copy(update={"evaluation": ev})
    return base
# AI Generated End
