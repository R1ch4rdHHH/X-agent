# AI Generated Start
"""Paths under project dataset/."""

from __future__ import annotations

from pathlib import Path

from xagent.shared.paths import project_dir


def dataset_root(project_id: str) -> Path:
    return project_dir(project_id) / "dataset"


def source_path(project_id: str) -> Path:
    return dataset_root(project_id) / "source.json"


def layout_path(project_id: str) -> Path:
    return dataset_root(project_id) / "layout.json"


def contract_path(project_id: str) -> Path:
    return dataset_root(project_id) / "contract.yaml"


def sidecars_dir(project_id: str) -> Path:
    return dataset_root(project_id) / "sidecars"


def generated_loader_path(project_id: str) -> Path:
    return dataset_root(project_id) / "generated_loader.py"

# AI Generated End
