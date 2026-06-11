# AI Generated Start
"""Load LLM-generated loader module (P3)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

from torch.utils.data import DataLoader


def build_custom_dataloader(
    project_id: str,
    contract: dict[str, Any],
    split: str,
) -> DataLoader:
    from xagent.dataset.paths import generated_loader_path

    path = generated_loader_path(project_id)
    if not path.is_file():
        raise FileNotFoundError(f"missing generated_loader.py for {project_id}")
    spec = importlib.util.spec_from_file_location(f"xagent_gen_loader_{project_id}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, "build_dataloader", None)
    if fn is None:
        raise AttributeError("generated_loader.py must define build_dataloader(contract, split)")
    return fn(contract, split)

# AI Generated End
