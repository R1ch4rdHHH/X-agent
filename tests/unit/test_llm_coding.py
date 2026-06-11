# AI Generated Start
"""LlmCodingService synth and repair."""

from __future__ import annotations

from pathlib import Path

import pytest

from xagent.m4_codegen.code_repair import CompileRepairExhausted, compile_and_validate_with_repair
from xagent.m4_codegen.compile import CompileError
from xagent.shared.dsl_models import ArchitectureDSL
from xagent.shared.llm_coding.recipes_synth import RECIPE_DATASET_CONTRACT
from xagent.shared.llm_coding.repair import extract_model_patch, extract_model_py
from xagent.shared.llm_coding.service import LlmCodingService
from xagent.shared.llm_coding.repair import RepairRunner, model_py_repair_recipe
from xagent.shared.llm_coding.types import RepairContext
from xagent.shared.llm_coding.types import RepairPolicy, SynthContext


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


def test_extract_model_py_from_json():
    raw = '{"model_py": "class GeneratedModel: pass"}'
    assert "GeneratedModel" in extract_model_py(raw)


def test_extract_model_patch_from_json():
    # AI Generated Start
    patch = extract_model_patch({"old_text": "return x", "new_text": "return x + 1"})
    assert patch is not None
    assert patch.old_text == "return x"
    assert patch.new_text == "return x + 1"
    # AI Generated End


def test_synth_dataset_contract_parses():
    svc = LlmCodingService()
    ctx = SynthContext(
        name="dataset_contract",
        payload={
            "layout": {},
            "user_note": "",
            "default_contract": {"kind": "tabular_csv"},
        },
    )

    def fake_llm(messages):
        return '{"contract": {"kind": "tabular_csv"}, "task_hints": {}, "risks": []}'

    result = svc.synth(RECIPE_DATASET_CONTRACT, ctx, llm_fn=fake_llm)
    assert result.ok
    assert result.data["draft"]["kind"] == "tabular_csv"


def test_compile_repair_via_llm_coding(tmp_path, monkeypatch):
    pid = "proj_llm_coding_repair"
    spec = {"task_type": "binary_classification", "project_id": pid}
    dsl = _simple_mlp(4)
    bundle = tmp_path / "bundle"
    calls = {"n": 0}

    def fake_validate(out, dsl_obj, *, skip_dry_run=False):
        calls["n"] += 1
        if calls["n"] == 1:
            raise CompileError("dry_run failed")

    monkeypatch.setattr("xagent.m4_codegen.compile.validate_bundle", fake_validate)
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.RepairRunner.repair_once",
        lambda *a, **k: True,
    )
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
    )
    assert Path(out).exists()
    assert calls["n"] >= 2


def test_compile_repair_exhausted_llm_coding(tmp_path, monkeypatch):
    dsl = _simple_mlp(4)
    bundle = tmp_path / "b2"
    monkeypatch.setattr(
        "xagent.m4_codegen.compile.validate_bundle",
        lambda *a, **k: (_ for _ in ()).throw(CompileError("fail")),
    )
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.RepairRunner.repair_once",
        lambda *a, **k: True,
    )
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.repair_policy_from_config",
        lambda: RepairPolicy(enabled=True, max_attempts=1, editable_paths=frozenset({"model.py"})),
    )
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.RepairRunner.extra_verifiers",
        lambda self: [],
    )
    with pytest.raises(CompileRepairExhausted):
        compile_and_validate_with_repair(
            dsl,
            {"task_type": "binary_classification"},
            str(bundle),
            skip_dry_run=True,
        )


def test_guard_rejects_invalid_syntax_before_write(tmp_path):
    # AI Generated Start
    from xagent.shared.llm_coding.guard import ArtifactGuard

    bundle = tmp_path / "bundle_syntax"
    bundle.mkdir(parents=True, exist_ok=True)
    model_py = bundle / "model.py"
    model_py.write_text("class GeneratedModel:\n    pass\n", encoding="utf-8")
    guard = ArtifactGuard(bundle, frozenset({"model.py"}))
    guard.snapshot(frozenset({"model.py"}))
    bad = "class GeneratedModel:\n    def forward(self, x):\n    return x\n"
    violations = guard.write("model.py", bad)
    assert violations and violations[0].startswith("syntax_error:")
    assert "pass" in model_py.read_text(encoding="utf-8")
    # AI Generated End


def test_patch_style_repair_once(tmp_path):
    # AI Generated Start
    bundle = tmp_path / "bundle_patch"
    bundle.mkdir(parents=True, exist_ok=True)
    model_py = bundle / "model.py"
    model_py.write_text(
        "import torch\n"
        "import torch.nn as nn\n"
        "class GeneratedModel(nn.Module):\n"
        "    def __init__(self):\n"
        "        super().__init__()\n"
        "    def forward(self, x):\n"
        "        return x\n",
        encoding="utf-8",
    )
    recipe = model_py_repair_recipe(verifiers=[])
    runner = RepairRunner()
    ok = runner.repair_once(
        recipe,
        RepairContext(bundle_dir=bundle, task_spec={"task_type": "regression"}, attempt=1),
        RepairPolicy(enabled=True, max_attempts=1, editable_paths=frozenset({"model.py"})),
        llm_fn=lambda _m: '{"old_text":"return x","new_text":"return x + 1"}',
    )
    assert ok
    assert "return x + 1" in model_py.read_text(encoding="utf-8")
    # AI Generated End


def test_repair_once_survives_syntax_error_from_llm(tmp_path):
    # AI Generated Start
    bundle = tmp_path / "bundle_bad_llm"
    bundle.mkdir(parents=True, exist_ok=True)
    model_py = bundle / "model.py"
    model_py.write_text(
        "import torch\nimport torch.nn as nn\n"
        "class GeneratedModel(nn.Module):\n"
        "    def forward(self, x):\n        return x\n",
        encoding="utf-8",
    )
    recipe = model_py_repair_recipe(verifiers=[])
    runner = RepairRunner()

    def bad_llm(_m):
        return '{"model_py": "class GeneratedModel:\\n    def forward(self, x):\\n    return x\\n"}'

    ok = runner.repair_once(
        recipe,
        RepairContext(bundle_dir=bundle, task_spec={"task_type": "regression"}, attempt=1),
        RepairPolicy(enabled=True, max_attempts=1, editable_paths=frozenset({"model.py"})),
        llm_fn=bad_llm,
    )
    assert ok is False
    assert "return x" in model_py.read_text(encoding="utf-8")
    # AI Generated End


def test_extra_verifiers_enable_train_smoke(monkeypatch):
    # AI Generated Start
    monkeypatch.setattr(
        "xagent.shared.llm_coding.repair.load_config",
        lambda: {"code_repair": {"train_smoke_enabled": True, "train_smoke_timeout_sec": 9}},
    )
    extras = RepairRunner().extra_verifiers()
    assert len(extras) == 1
    assert extras[0].__class__.__name__ == "TrainSmokeVerifier"
    assert getattr(extras[0], "timeout_sec") == 9
    # AI Generated End
# AI Generated End
