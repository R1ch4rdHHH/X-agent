# AI Generated Start
"""Synth recipe: materialized catalog bundle → LLM patch model.py + train hooks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from xagent.models.deviation import DeviationExceeded, check_deviation_budget
from xagent.models.lineage import record_deviation
from xagent.models.model_config import DeviationRecord, ModelConfig
from xagent.shared.llm_coding.guard import ArtifactGuard
from xagent.shared.llm_coding.invoke import LlmInvoke
from xagent.shared.llm_coding.repair import extract_model_patch, extract_model_py
from xagent.shared.llm_coding.train_guard import BundleArtifactGuard
from xagent.shared.llm_client import parse_json_response


def _build_synth_messages(bundle_dir: Path, model_config: ModelConfig, task_spec: dict) -> list[dict[str, str]]:
    model_py = (bundle_dir / "model.py").read_text(encoding="utf-8")
    train_py = (bundle_dir / "train.py").read_text(encoding="utf-8") if (bundle_dir / "train.py").exists() else ""
    manifest = {}
    mp = bundle_dir / "editable_manifest.json"
    if mp.exists():
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    prompt = {
        "template_id": model_config.template_id,
        "model_config": model_config.to_dict(),
        "task_spec_summary": {
            "task_type": task_spec.get("task_type"),
            "primary_metric": task_spec.get("primary_metric"),
        },
        "coding_brief": model_config.coding_brief,
        "current_model_py": model_py[:12000],
        "current_train_py_excerpt": train_py[:8000],
        "editable_manifest": manifest,
        "rules": [
            "可改 model.py 全文；train.py 仅 editable_manifest.train_py.functions 列出的函数",
            "禁止改 main()",
            "输出 JSON：优先 train_hooks:{fn:源码} 或 old_text/new_text 补丁；或 model_py 全量",
            "必须含 deviation_rationale",
        ],
    }
    return [
        {
            "role": "system",
            "content": "你是 Model Zoo catalog 编码助手。按 brief 修改 starter，只输出一个 JSON 对象。",
        },
        {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
    ]


def apply_bundle_synth_response(
    bundle_dir: str | Path,
    raw: dict[str, Any],
    *,
    baseline: bool = False,
) -> DeviationRecord:
    root = Path(bundle_dir)
    before_model = (root / "model.py").read_text(encoding="utf-8")
    before_train = (root / "train.py").read_text(encoding="utf-8") if (root / "train.py").exists() else ""
    guard = BundleArtifactGuard(root)
    guard.snapshot(frozenset({"model.py", "train.py"}))
    files_touched: list[str] = []
    rationale = str(raw.get("deviation_rationale") or raw.get("rationale") or "")

    hooks = raw.get("train_hooks")
    if isinstance(hooks, dict):
        for fn, src in hooks.items():
            v = guard.write_train_function(str(fn), str(src))
            if v:
                raise DeviationExceeded(f"train hook {fn}: {v[0]}")
            files_touched.append(f"train.py:{fn}")

    patch = extract_model_patch(raw)
    after_model = before_model
    if patch is not None and patch.old_text and before_model.count(patch.old_text) == 1:
        after_model = before_model.replace(patch.old_text, patch.new_text, 1)
        files_touched.append("model.py")
    elif raw.get("model_py"):
        after_model = extract_model_py(raw)
        files_touched.append("model.py")

    if after_model != before_model:
        v = guard.write("model.py", after_model)
        if v:
            guard.rollback()
            raise DeviationExceeded(f"model.py: {v[0]}")

    after_train = (root / "train.py").read_text(encoding="utf-8") if (root / "train.py").exists() else ""
    lm, lt = guard.diff_stats(after_model, after_train)
    level = "none"
    if files_touched:
        level = "partial_train" if any("train.py" in f for f in files_touched) else "patch"
    if raw.get("model_py") and lm > 80:
        level = "rewrite_model"
    check_deviation_budget(
        lines_model=lm,
        lines_train=lt,
        level=level,
        rationale=rationale,
        baseline=baseline,
    )
    rec = DeviationRecord(level=level, files_touched=files_touched, lines_changed=lm + lt, rationale=rationale)
    record_deviation(root, rec)
    return rec


def synth_catalog_bundle(
    bundle_dir: str | Path,
    model_config: ModelConfig,
    task_spec: dict[str, Any],
    *,
    project_id: str | None = None,
    baseline: bool = False,
    llm_fn: Any = None,
) -> DeviationRecord:
    from xagent.shared.config import load_config

    cfg = load_config().get("model_coding") or {}
    if not bool(cfg.get("synth_on_materialize", True)):
        return DeviationRecord()
    if not (model_config.coding_brief or "").strip() and model_config.use_starter not in (
        "llm_patch",
        "llm_rewrite",
    ):
        return DeviationRecord()

    messages = _build_synth_messages(Path(bundle_dir), model_config, task_spec)
    invoke = LlmInvoke()
    text = (
        llm_fn(messages)
        if llm_fn
        else invoke.call(messages, project_id=project_id, module="m4", label="bundle_from_catalog")
    )
    raw = parse_json_response(text)
    return apply_bundle_synth_response(bundle_dir, raw, baseline=baseline)
# AI Generated End
