# AI Generated Start
"""ModelSpec IR — template + slots + heads."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class BlockRef(BaseModel):
    block: str
    params: dict[str, Any] = Field(default_factory=dict)


class ModelSpec(BaseModel):
    api_version: str = "model_spec/v1"
    name: str = "unnamed"
    template_id: str
    input: dict[str, Any] = Field(default_factory=dict)
    slots: dict[str, BlockRef] = Field(default_factory=dict)
    heads: dict[str, BlockRef] = Field(default_factory=dict)
    training: dict[str, Any] = Field(default_factory=dict)
    mutations: list[dict[str, Any]] = Field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="python")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ModelSpec:
        slots_raw = data.get("slots") or {}
        heads_raw = data.get("heads") or {}
        slots = {k: BlockRef.model_validate(v) if isinstance(v, dict) else v for k, v in slots_raw.items()}
        heads = {k: BlockRef.model_validate(v) if isinstance(v, dict) else v for k, v in heads_raw.items()}
        return cls(
            api_version=str(data.get("api_version") or "model_spec/v1"),
            name=str(data.get("name") or "unnamed"),
            template_id=str(data["template_id"]),
            input=dict(data.get("input") or {}),
            slots=slots,
            heads=heads,
            training=dict(data.get("training") or {}),
            mutations=list(data.get("mutations") or []),
        )


def load_model_spec_dict(path: str) -> dict[str, Any]:
    import yaml
    from pathlib import Path

    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
# AI Generated End
