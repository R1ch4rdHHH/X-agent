# AI Generated Start
"""Load config.yaml and .env."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parents[3]


def project_root() -> Path:
    return _ROOT


def _resolve_env(value: str) -> str:
    if isinstance(value, str) and value.startswith("env/"):
        return os.environ.get(value[4:], "")
    return value


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    load_dotenv(_ROOT / ".env")
    path = config_path or _ROOT / "config.yaml"
    if not path.exists():
        path = _ROOT / "config.yaml.example"
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    llm = dict(raw.get("llm") or {})
    for key in ("api_key", "base_url", "model"):
        if key in llm and isinstance(llm[key], str):
            llm[key] = _resolve_env(llm[key])
    raw["llm"] = llm
    storage = dict(raw.get("storage") or {})
    dl = storage.get("data_lake_path", "./data_lake")
    storage["data_lake_path"] = str(_ROOT / dl) if not Path(dl).is_absolute() else dl
    mr = storage.get("model_registry_path", "./model_registry")
    storage["model_registry_path"] = str(_ROOT / mr) if not Path(mr).is_absolute() else mr
    raw["storage"] = storage
    web = dict(raw.get("web") or {})
    raw["web"] = web
    return raw


def web_config(config: dict[str, Any] | None = None) -> dict[str, Any]:
    return dict((config or load_config()).get("web") or {})


def get_data_lake_path(config: dict[str, Any] | None = None) -> Path:
    return Path((config or load_config())["storage"]["data_lake_path"])
# AI Generated End
