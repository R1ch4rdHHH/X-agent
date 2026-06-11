# AI Generated Start
"""Synth recipes for M1/M2/M3/P3 LLM structured outputs."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from xagent.dataset.contract import default_contract_from_layout, write_contract
from xagent.dataset.paths import generated_loader_path
from xagent.dataset.profile.scan import load_layout
from xagent.m12_security.ast_scan import scan_code
from xagent.shared.dsl_models import ArchitectureDSL, parse_dsl_list
from xagent.shared.llm_coding.types import SynthContext, SynthResult
from xagent.shared.llm_client import parse_json_response
from xagent.shared.llm_yaml_util import strip_markdown_code_fence


@dataclass
class SynthRecipe:
    name: str
    build_messages: Callable[[SynthContext], list[dict[str, str]]]
    parse: Callable[[str], Any]
    normalize: Callable[[Any, SynthContext], Any] | None = None
    materialize: Callable[[Any, SynthContext], SynthResult] | None = None
    module: str = "llm_coding"
    default_label: str | None = None


def _draft_contract_messages(ctx: SynthContext) -> list[dict[str, str]]:
    system = """你是 X-Agent 数据集契约助手。根据 layout.json 输出 JSON（无 Markdown）：
{
  "dataset_kind": "pt_shards_mmoe|tabular_csv|tabular_parquet|custom",
  "contract": { ... dataset_contract fields ... },
  "task_hints": { "task_family": "...", "primary_metric": "..." },
  "risks": ["..."]
}
优先使用内置 kind；仅当结构无法匹配时使用 custom。"""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(ctx.payload, ensure_ascii=False)},
    ]


def _normalize_contract(parsed: dict[str, Any], ctx: SynthContext) -> dict[str, Any]:
    fallback = ctx.payload.get("default_contract") or {}
    contract = parsed.get("contract") if isinstance(parsed.get("contract"), dict) else dict(fallback)
    if not contract.get("kind"):
        contract["kind"] = parsed.get("dataset_kind") or fallback.get("kind")
    return {
        "draft": contract,
        "task_hints": parsed.get("task_hints") or {},
        "risks": parsed.get("risks") or [],
        "raw_llm": parsed,
    }


def _custom_loader_messages(ctx: SynthContext) -> list[dict[str, str]]:
    system = """生成 Python 模块 generated_loader.py，仅包含：
import torch
from torch.utils.data import DataLoader

def build_dataloader(contract: dict, split: str) -> DataLoader:
    ...
禁止 os.system、subprocess、网络请求。使用 torch.load(weights_only=True)。"""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(ctx.payload, ensure_ascii=False)},
    ]


def _parse_loader_code(raw: str) -> str:
    fenced = re.search(r"```(?:python)?\s*([\s\S]*?)```", raw)
    if fenced:
        return fenced.group(1).strip()
    return raw.strip()


def _materialize_loader(code: str, ctx: SynthContext) -> SynthResult:
    import tempfile

    project_id = str(ctx.payload.get("project_id") or ctx.project_id or "")
    contract = dict(ctx.payload.get("contract") or {})

    def _scan_text(src: str) -> list[str]:
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as tmp:
            tmp.write(src)
            tmp.flush()
            return scan_code(tmp.name)

    violations = _scan_text(code)
    if violations:
        return SynthResult(ok=False, error=f"loader code failed security scan: {violations}")
    path = generated_loader_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code.strip() + "\n", encoding="utf-8")
    contract["kind"] = "custom"
    loader = contract.setdefault("loader", {})
    loader["plugin"] = "generated.loader"
    write_contract(project_id, contract)
    return SynthResult(ok=True, data=code, artifacts=[str(path)])


def _architecture_messages(ctx: SynthContext) -> list[dict[str, str]]:
    schema_hint = (
        "Output a YAML list. Each item MUST use this schema only (no other keys):\n"
        "name: string\n"
        "nodes:\n"
        "  - id: linear1\n"
        "    params:\n"
        "      type: Linear\n"
        "      params: {in_features: <input_dim>, out_features: 128}\n"
        "edges:\n"
        "  - [linear1, bn1]\n"
        "Use node params.type in {Linear, BatchNorm1d, ReLU, Dropout}. "
        "Final Linear out_features MUST equal nn_output_dim from task_spec_summary. "
        "Do not wrap in markdown fences."
    )
    return [
        {"role": "system", "content": schema_hint},
        {"role": "user", "content": json.dumps(ctx.payload, ensure_ascii=False)},
    ]


def _parse_architecture_yaml(raw: str) -> list[ArchitectureDSL]:
    return parse_dsl_list(strip_markdown_code_fence(raw))


def _task_spec_messages(ctx: SynthContext) -> list[dict[str, str]]:
    return ctx.payload.get("messages") or []


def _manifest_messages(ctx: SynthContext) -> list[dict[str, str]]:
    return ctx.payload.get("messages") or []


RECIPE_DATASET_CONTRACT = SynthRecipe(
    name="dataset_contract",
    build_messages=_draft_contract_messages,
    parse=parse_json_response,
    normalize=_normalize_contract,
    module="dataset",
    default_label="draft_contract",
)

RECIPE_CUSTOM_LOADER = SynthRecipe(
    name="custom_loader",
    build_messages=_custom_loader_messages,
    parse=_parse_loader_code,
    materialize=_materialize_loader,
    module="dataset",
    default_label="custom_loader",
)

RECIPE_ARCHITECTURE_DSL = SynthRecipe(
    name="architecture_dsl",
    build_messages=_architecture_messages,
    parse=_parse_architecture_yaml,
    module="m3",
    default_label="architectures",
)

RECIPE_TASK_SPEC_LLM = SynthRecipe(
    name="task_spec_llm",
    build_messages=_task_spec_messages,
    parse=parse_json_response,
    module="m1",
    default_label="task_spec",
)

RECIPE_MANIFEST_LLM = SynthRecipe(
    name="manifest_llm",
    build_messages=_manifest_messages,
    parse=parse_json_response,
    module="m2",
    default_label="manifest",
)


def get_synth_recipe(name: str) -> SynthRecipe:
    registry = {
        "dataset_contract": RECIPE_DATASET_CONTRACT,
        "custom_loader": RECIPE_CUSTOM_LOADER,
        "architecture_dsl": RECIPE_ARCHITECTURE_DSL,
        "task_spec_llm": RECIPE_TASK_SPEC_LLM,
        "manifest_llm": RECIPE_MANIFEST_LLM,
    }
    if name not in registry:
        raise KeyError(f"unknown synth recipe: {name}")
    return registry[name]


def build_dataset_contract_context(
    project_id: str,
    *,
    user_note: str = "",
) -> SynthContext:
    layout = load_layout(project_id) or {}
    fallback = default_contract_from_layout(project_id, layout)
    return SynthContext(
        name="dataset_contract",
        project_id=project_id,
        module="dataset",
        label="draft_contract",
        payload={
            "layout": layout,
            "user_note": user_note,
            "default_contract": fallback,
        },
    )


def build_custom_loader_context(project_id: str, contract: dict[str, Any]) -> SynthContext:
    layout = load_layout(project_id) or {}
    return SynthContext(
        name="custom_loader",
        project_id=project_id,
        module="dataset",
        label="custom_loader",
        payload={"project_id": project_id, "contract": contract, "layout": layout},
    )
# AI Generated End
