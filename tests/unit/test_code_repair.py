# AI Generated Start
"""LLM model.py repair loop."""

from __future__ import annotations

from pathlib import Path
import pytest

from xagent.m4_codegen.code_repair import CompileRepairExhausted, compile_and_validate_with_repair
from xagent.m4_codegen.compile import CompileError
from xagent.shared.dsl_models import ArchitectureDSL


def _simple_mlp(dim: int = 4) -> ArchitectureDSL:
    return ArchitectureDSL.model_validate(
        {
            "name": "repair_mlp",
            "nodes": [
                {"id": "input", "params": {"type": "Linear", "params": {"in_features": dim, "out_features": 8}}},
                {"id": "out", "params": {"type": "Linear", "params": {"in_features": 8, "out_features": 1}}},
            ],
            "edges": [["input", "out"]],
        }
    )


def test_compile_repair_succeeds_after_llm_fix(tmp_path, monkeypatch):
    pid = "proj_test_repair_ok"
    spec = {"task_type": "binary_classification", "project_id": pid}
    dsl = _simple_mlp(4)
    bundle = tmp_path / "bundle"
    calls = {"n": 0}

    def fake_validate(out, dsl_obj, *, skip_dry_run=False):
        calls["n"] += 1
        if calls["n"] == 1:
            raise CompileError("dry_run failed: matmul dim mismatch")
        return ""

    def fake_llm(_messages):
        return '{"model_py": "import torch\\nimport torch.nn as nn\\nclass GeneratedModel(nn.Module):\\n    def __init__(self):\\n        super().__init__()\\n        self.fc = nn.Linear(4, 1)\\n    def forward(self, x):\\n        return self.fc(x)\\n"}'

    monkeypatch.setattr("xagent.m4_codegen.compile.validate_bundle", fake_validate)
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.RepairRunner.repair_once",
        lambda *a, **k: True,
    )
    from xagent.shared.llm_coding.types import RepairPolicy

    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.repair_policy_from_config",
        lambda: RepairPolicy(enabled=True, max_attempts=3, editable_paths=frozenset({"model.py"})),
    )
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.RepairRunner.extra_verifiers",
        lambda self: [],
    )

    out = compile_and_validate_with_repair(
        dsl,
        spec,
        str(bundle),
        project_id=pid,
        skip_dry_run=False,
        llm_fn=fake_llm,
    )
    assert Path(out).exists()
    assert calls["n"] >= 2


def test_compile_repair_exhausted(tmp_path, monkeypatch):
    pid = "proj_test_repair_fail"
    spec = {"task_type": "binary_classification", "project_id": pid}
    dsl = _simple_mlp(4)
    bundle = tmp_path / "bundle2"

    monkeypatch.setattr(
        "xagent.m4_codegen.compile.validate_bundle",
        lambda *a, **k: (_ for _ in ()).throw(CompileError("always fail")),
    )
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.RepairRunner.repair_once",
        lambda *a, **k: True,
    )
    from xagent.shared.llm_coding.types import RepairPolicy

    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.repair_policy_from_config",
        lambda: RepairPolicy(enabled=True, max_attempts=2, editable_paths=frozenset({"model.py"})),
    )
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.RepairRunner.extra_verifiers",
        lambda self: [],
    )

    with pytest.raises(CompileRepairExhausted):
        compile_and_validate_with_repair(
            dsl,
            spec,
            str(bundle),
            project_id=pid,
            skip_dry_run=True,
        )
# AI Generated End
