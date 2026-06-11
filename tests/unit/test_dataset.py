# AI Generated Start
"""Dataset registry, profile, contract (P0-P3)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from xagent.dataset.contract import default_contract_from_layout, load_contract, write_contract
from xagent.dataset.profile.scanners import detect_kind, scan_path
from xagent.dataset.registry import register_dataset_path
from xagent.shared.paths import ensure_project_dirs, project_dir


def test_detect_kind_pt_layout(tmp_path: Path):
    for split in ("train", "val", "test"):
        d = tmp_path / split / "20250101"
        d.mkdir(parents=True)
        (d / "part.pt").write_bytes(b"")
    counts = {".pt": 3}
    assert detect_kind(tmp_path, counts) == "pt_shards_mmoe"


def test_register_csv_project(tmp_path: Path, monkeypatch):
    lake = tmp_path / "lake"
    lake.mkdir()
    monkeypatch.setenv("XAGENT_DATA_LAKE", str(lake))
    csv = tmp_path / "data.csv"
    csv.write_text("a,b,target\n1,2,0\n3,4,1\n", encoding="utf-8")
    pid = "proj_testcsv01"
    ensure_project_dirs(pid)
    register_dataset_path(pid, str(csv))
    layout = json.loads((project_dir(pid) / "dataset" / "layout.json").read_text())
    assert layout.get("detected_kind") == "tabular_csv"
    contract = default_contract_from_layout(pid, layout)
    write_contract(pid, contract)
    loaded = load_contract(pid)
    assert loaded and loaded.get("kind") == "tabular_csv"


def test_default_mmoe_contract_from_layout():
    layout = {
        "detected_kind": "pt_shards_mmoe",
        "root_path": "/data/foo",
        "schema_hints": {"input_dim": 42, "data_modality": "sharded_tensor"},
    }
    c = default_contract_from_layout("proj_x", layout)
    assert c["kind"] == "pt_shards_mmoe"
    assert c["schema"]["input_dim"] == 42
    assert c["loader"]["plugin"] == "builtin.mmoe_pt"

# AI Generated End
