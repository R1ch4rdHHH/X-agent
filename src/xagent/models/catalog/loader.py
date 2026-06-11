# AI Generated Start
"""Load Model Zoo catalog (meta, starter, default_config)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from xagent.models.catalog.bootstrap import _ALIASES, bootstrap_all, resolve_catalog_dir
from xagent.models.model_config import EditableManifest, ModelConfig

_CATALOG_ROOT = Path(__file__).resolve().parent

# Ensure bootstrapped templates exist on first import
try:
    bootstrap_all()
except Exception:
    pass


def catalog_root() -> Path:
    return _CATALOG_ROOT


def template_dir(template_id: str) -> Path:
    resolved = resolve_catalog_dir(template_id)
    if resolved is None:
        raise FileNotFoundError(f"catalog template not found: {template_id}")
    return resolved


def load_meta(template_id: str) -> dict[str, Any]:
    direct = _CATALOG_ROOT / template_id
    stub_meta = direct / "meta.yaml"
    if stub_meta.is_file():
        meta = yaml.safe_load(stub_meta.read_text(encoding="utf-8")) or {}
        meta["template_id"] = template_id
        alias = meta.get("alias_of") or _ALIASES.get(template_id)
        if alias:
            meta["alias_of"] = str(alias)
        return meta
    path = template_dir(template_id) / "meta.yaml"
    meta = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    meta["template_id"] = template_id
    if template_id in {"pt_shards_mmoe_v1"}:
        meta["alias_of"] = "dragonnet_v1"
    return meta


def load_default_config(template_id: str) -> dict[str, Any]:
    path = template_dir(template_id) / "default_config.yaml"
    if not path.exists():
        return {"api_version": "model_config/v1", "template_id": template_id}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def starter_dir(template_id: str) -> Path:
    return template_dir(template_id) / "starter"


def has_starter(template_id: str) -> bool:
    try:
        return (starter_dir(template_id) / "model.py").is_file()
    except FileNotFoundError:
        return False


def list_examples(template_id: str) -> list[dict[str, str]]:
    ex_dir = template_dir(template_id) / "examples"
    if not ex_dir.is_dir():
        return []
    out: list[dict[str, str]] = []
    for p in sorted(ex_dir.glob("*.yaml")):
        out.append({"name": p.stem, "path": str(p.relative_to(_CATALOG_ROOT))})
    return out


def editable_manifest_from_meta(template_id: str) -> EditableManifest:
    meta = load_meta(template_id)
    editable = meta.get("editable") or {}
    train = editable.get("train_py") or {}
    return EditableManifest(
        template_id=template_id,
        model_py=str(editable.get("model_py") or "full"),
        train_py={
            "functions": list(train.get("functions") or []),
            "frozen": list(train.get("frozen") or ["main"]),
        },
    )


def list_catalog_templates() -> list[str]:
    ids: set[str] = set()
    if _CATALOG_ROOT.is_dir():
        for p in _CATALOG_ROOT.iterdir():
            if p.is_dir() and (p / "meta.yaml").exists():
                ids.add(p.name)
    try:
        bootstrap_all()
    except Exception:
        pass
    for p in _CATALOG_ROOT.iterdir():
        if p.is_dir() and (p / "meta.yaml").exists():
            ids.add(p.name)
    from xagent.models.catalog.bootstrap import _ALIASES, _TEMPLATE_META

    ids.update(_ALIASES.keys())
    ids.update(_TEMPLATE_META.keys())
    return sorted(ids)


def catalog_entry(template_id: str) -> dict[str, Any]:
    """Full catalog card for API/UI."""
    meta = load_meta(template_id)
    return {
        "template_id": template_id,
        "label": meta.get("label") or template_id,
        "paradigms": meta.get("paradigms") or [],
        "task_types": meta.get("task_types") or [],
        "phase": meta.get("phase"),
        "has_starter": has_starter(template_id),
        "capabilities": meta.get("capabilities"),
        "anti_patterns": meta.get("anti_patterns") or [],
        "default_config": load_default_config(template_id),
        "editable": meta.get("editable"),
        "examples": list_examples(template_id),
        "alias_of": meta.get("alias_of"),
    }


def build_model_config_for_template(
    template_id: str,
    *,
    name: str,
    input_dim: int,
    out_dim: int = 1,
    overlay: dict[str, Any] | None = None,
) -> ModelConfig:
    from xagent.models.model_config import merge_model_config

    raw = load_default_config(template_id)
    raw["template_id"] = template_id
    raw["name"] = name
    inp = dict(raw.get("input") or {})
    inp.setdefault("dim", input_dim)
    inp.setdefault("out_dim", out_dim)
    raw["input"] = inp
    base = ModelConfig.from_dict(raw)
    return merge_model_config(base, overlay)
# AI Generated End
