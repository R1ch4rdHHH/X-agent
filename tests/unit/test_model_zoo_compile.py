# AI Generated Start
"""Model Zoo compile + dry_run tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from xagent.models.compile_bundle import compile_model_spec
from xagent.models.registry import build_default_spec


@pytest.fixture
def discriminative_task_spec() -> dict:
    return {
        "task_type": "binary_classification",
        "modeling_paradigm": "discriminative",
        "data": {"target_column": "target", "positive_label": 1},
        "test_size": 0.2,
        "random_seed": 42,
    }


def test_compile_model_spec_dry_run(tmp_path: Path, discriminative_task_spec: dict):
    spec = build_default_spec(discriminative_task_spec, input_dim=10, out_dim=1, name="compile_test")
    out = compile_model_spec(spec, discriminative_task_spec, str(tmp_path))
    root = Path(out)
    assert (root / "model.py").exists()
    assert (root / "train.py").exists()
    assert (root / "model_spec.yaml").exists()
    assert (root / "zoo_modules.py").exists()
# AI Generated End
