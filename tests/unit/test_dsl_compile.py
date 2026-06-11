# AI Generated Start
import pytest

from xagent.m4_codegen.compile import compile_and_validate, dry_run_available
from xagent.shared.dsl_models import ArchitectureDSL


def _simple_mlp(dim: int = 3) -> ArchitectureDSL:
    return ArchitectureDSL.model_validate(
        {
            "name": "test_mlp",
            "nodes": [
                {"id": "input", "params": {"type": "Linear", "params": {"in_features": dim, "out_features": 16}}},
                {"id": "bn1", "params": {"type": "BatchNorm1d", "params": {"num_features": 16}}},
                {"id": "relu1", "params": {"type": "ReLU", "params": {}}},
                {"id": "out", "params": {"type": "Linear", "params": {"in_features": 16, "out_features": 1}}},
            ],
            "edges": [["input", "bn1"], ["bn1", "relu1"], ["relu1", "out"]],
        }
    )


def test_compile_dry_run(tmp_path):
    dsl = _simple_mlp()
    spec = {"task_type": "binary_classification", "data": {"target_column": "churn"}}
    bundle = compile_and_validate(dsl, spec, str(tmp_path / "bundle"))
    assert (tmp_path / "bundle" / "train.py").exists()
    assert (tmp_path / "bundle" / "model_structure.txt").exists()
    assert bundle


@pytest.mark.skipif(not dry_run_available(), reason="torch required for dry_run")
def test_compile_multiclass_dry_run_fit(tmp_path):
    dsl = ArchitectureDSL.model_validate(
        {
            "name": "mlp3",
            "nodes": [
                {"id": "input", "params": {"type": "Linear", "params": {"in_features": 2, "out_features": 8}}},
                {"id": "relu1", "params": {"type": "ReLU", "params": {}}},
                {"id": "out", "params": {"type": "Linear", "params": {"in_features": 8, "out_features": 3}}},
            ],
            "edges": [["input", "relu1"], ["relu1", "out"]],
        }
    )
    spec = {"task_type": "multiclass", "data": {"target_column": "species"}}
    bundle = compile_and_validate(dsl, spec, str(tmp_path / "m3"))
    assert "dry_run fit ok" in (tmp_path / "m3" / "model_structure.txt").read_text(encoding="utf-8")
    assert bundle
# AI Generated End
