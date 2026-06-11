# AI Generated Start
"""Format and persist model structure for training logs and UI."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from xagent.shared.dsl_models import ArchitectureDSL

STRUCTURE_FILE = "model_structure.txt"
DSL_FILE = "architecture.dsl.yaml"


def format_structure_from_dsl(dsl: ArchitectureDSL) -> str:
    lines = [
        "=" * 60,
        f"模型结构 · {dsl.name}",
        "=" * 60,
        "",
        "【节点】",
    ]
    for n in dsl.nodes:
        lines.append(f"  {n.id}: {n.params.type} {n.params.params}")
    if dsl.edges:
        lines.append("")
        lines.append("【连接 (from → to)】")
        for a, b in dsl.edges:
            lines.append(f"  {a} → {b}")
    lines.append("")
    return "\n".join(lines)


def append_torch_module_summary(bundle_dir: Path, header: str) -> str:
    """Try to instantiate GeneratedModel and append str(model); keep header on failure."""
    import sys

    model_py = bundle_dir / "model.py"
    if not model_py.exists():
        return header
    bdir = str(bundle_dir.resolve())
    try:
        if bdir not in sys.path:
            sys.path.insert(0, bdir)
        from model import GeneratedModel  # type: ignore

        import torch

        model = GeneratedModel()
        meta_path = bundle_dir / "metadata.json"
        input_dim = 8
        if meta_path.exists():
            import json

            input_dim = int(json.loads(meta_path.read_text(encoding="utf-8")).get("input_dim", 8))
        lines = [header, "【PyTorch Module】", str(model), ""]
        try:
            x = torch.randn(2, input_dim)
            with torch.no_grad():
                y = model(x)
            lines.append(f"【前向试跑】 input {tuple(x.shape)} → output {tuple(y.shape)}")
        except Exception as exc:
            lines.append(f"【前向试跑】 跳过: {exc}")
        lines.append("")
        return "\n".join(lines)
    except Exception as exc:
        msg = str(exc)
        if "torch" in msg.lower() or "No module named" in msg:
            return (
                header
                + "\n【PyTorch Module】 预览跳过: 当前为编译/写日志的后端 Python（常无 torch）；"
                "实际训练在 conda 子进程（如 gpt1）中执行，启动后会打印完整 GeneratedModel。\n"
            )
        return header + f"\n【PyTorch Module】 加载跳过: {exc}\n"
    finally:
        if bdir in sys.path:
            sys.path.remove(bdir)


def write_bundle_artifacts(
    bundle_dir: str | Path,
    dsl: ArchitectureDSL,
    *,
    dry_run_stdout: str = "",
) -> str:
    root = Path(bundle_dir)
    root.mkdir(parents=True, exist_ok=True)
    (root / DSL_FILE).write_text(
        yaml.safe_dump(dsl.model_dump(), allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    text = format_structure_from_dsl(dsl)
    if dry_run_stdout.strip():
        text += "\n【编译期 dry_run 输出】\n" + dry_run_stdout.strip() + "\n"
    text = append_torch_module_summary(root, text)
    (root / STRUCTURE_FILE).write_text(text, encoding="utf-8")
    return text


def read_model_structure(bundle_dir: str | Path) -> str:
    path = Path(bundle_dir) / STRUCTURE_FILE
    if path.exists():
        return path.read_text(encoding="utf-8", errors="replace")
    dsl_path = Path(bundle_dir) / DSL_FILE
    if dsl_path.exists():
        try:
            raw = yaml.safe_load(dsl_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return format_structure_from_dsl(ArchitectureDSL.model_validate(raw))
        except Exception:
            pass
    model_py = Path(bundle_dir) / "model.py"
    if model_py.exists():
        return f"（无 {STRUCTURE_FILE}，请查看 model.py）\n\n{model_py.read_text(encoding='utf-8', errors='replace')[:4000]}"
    return "（暂无模型结构摘要）"


def structure_log_header(bundle_dir: str | Path | None, *, runner_type: str = "nn") -> str:
    if not bundle_dir:
        return ""
    root = Path(bundle_dir)
    if runner_type == "ml":
        return (
            "=" * 60 + "\n"
            "ML 基线训练（非 PyTorch GeneratedModel）\n"
            "=" * 60 + "\n"
            f"code_bundle: {root}\n\n"
        )
    body = read_model_structure(root)
    return body + "\n" + ("-" * 60) + "\n训练日志\n" + ("-" * 60) + "\n"
# AI Generated End
