# AI Generated Start
"""Bounded repair loop and model.py repair recipe."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from xagent.m4_codegen.compile import write_bundle_from_dsl
from xagent.shared.config import load_config
from xagent.shared.llm_coding.errors import CompileRepairExhausted
from xagent.shared.dsl_models import ArchitectureDSL
from xagent.shared.llm_coding.clip import ERROR_CLIP, SOURCE_CLIP, clip_text
from xagent.shared.llm_coding.guard import ArtifactGuard
from xagent.shared.llm_coding.invoke import LlmInvoke
from xagent.shared.llm_coding.types import LlmFn, RepairContext, RepairPolicy
from xagent.shared.llm_coding.verifiers import Verifier, VerifierError
from xagent.shared.llm_client import parse_json_response

EDITABLE_MODEL_FILES = frozenset({"model.py"})


def _code_repair_cfg() -> dict[str, Any]:
    return dict(load_config().get("code_repair") or {})


def should_use_llm_repair(*, baseline: bool = False) -> bool:
    """Whether LLM repair runs for this workflow stage."""
    cfg = _code_repair_cfg()
    if not bool(cfg.get("enabled", True)):
        return False
    if baseline:
        return bool(cfg.get("enabled_on_baseline", True))
    return bool(cfg.get("enabled_on_search", True))


def repair_policy_from_config() -> RepairPolicy:
    cfg = _code_repair_cfg()
    names = cfg.get("editable_files") or ["model.py"]
    allowed = frozenset(str(n) for n in names) & EDITABLE_MODEL_FILES or frozenset({"model.py"})
    return RepairPolicy(
        enabled=bool(cfg.get("enabled", True)),
        max_attempts=int(cfg.get("max_llm_repairs", 3)),
        editable_paths=allowed,
    )


def _strip_code_fence(text: str) -> str:
    t = text.strip()
    m = re.search(r"```(?:python)?\s*([\s\S]*?)```", t)
    if m:
        return m.group(1).strip()
    return t


def extract_model_py(raw: dict[str, Any] | str) -> str:
    if isinstance(raw, str):
        text = raw.strip()
        if text.startswith("{"):
            try:
                return extract_model_py(json.loads(text))
            except json.JSONDecodeError:
                pass
        return _strip_code_fence(text)
    if isinstance(raw, dict):
        for key in ("model_py", "model_code", "code", "fixed_model_py"):
            if raw.get(key):
                return _strip_code_fence(str(raw[key]))
    raise ValueError("LLM response missing model_py")


@dataclass
class RepairRecipe:
    name: str
    editable_paths: frozenset[str]
    build_messages: Callable[[RepairContext], list[dict[str, str]]]
    extract: Callable[[Any], str]
    verifiers: list[Verifier]
    module: str = "m4"
    label_prefix: str = "code_repair"


@dataclass
class RepairPatch:
    old_text: str
    new_text: str


def model_py_repair_recipe(*, verifiers: list[Verifier]) -> RepairRecipe:
    def build_messages(ctx: RepairContext) -> list[dict[str, str]]:
        root = Path(ctx.bundle_dir)
        before = (root / "model.py").read_text(encoding="utf-8") if (root / "model.py").exists() else ""
        task_spec = ctx.task_spec
        prompt = {
            "task_spec_summary": {
                "task_type": task_spec.get("task_type"),
                "modeling_paradigm": task_spec.get("modeling_paradigm"),
                "primary_metric": task_spec.get("primary_metric"),
            },
            "error": clip_text(ctx.last_error, ERROR_CLIP),
            "current_model_py": clip_text(before, SOURCE_CLIP),
            "rules": [
                "只修复 model.py，输出完整可运行文件",
                "保持 class GeneratedModel(nn.Module) 与 forward(self, x, t=None) 为类方法（与 __init__ 同级缩进，禁止写在 __init__ 内部）",
                "若 backbone 返回 dict，在 forward 中解包为单个 torch.Tensor 再 return",
                "不要 import 项目外路径；仅 torch/nn 等常规依赖",
                "优先输出补丁 JSON：{\"old_text\":\"...\",\"new_text\":\"...\"}（old_text 必须来自当前文件且唯一匹配）",
                "若无法稳定补丁，再输出完整 JSON：{\"model_py\": \"...完整 python 源码...\"}",
            ],
        }
        return [
            {
                "role": "system",
                "content": (
                    "你是 PyTorch 代码修复助手。根据编译/dry_run 报错修改 model.py。"
                    "只输出一个 JSON 对象。优先 old_text/new_text 补丁；其次 model_py 全量。"
                    "不要修改 train.py 或其它文件。"
                ),
            },
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
        ]

    return RepairRecipe(
        name="model_py_compile",
        editable_paths=EDITABLE_MODEL_FILES,
        build_messages=build_messages,
        extract=extract_model_py,
        verifiers=verifiers,
    )


def extract_model_patch(raw: dict[str, Any] | None) -> RepairPatch | None:
    if not isinstance(raw, dict):
        return None
    old_text = str(raw.get("old_text") or "").strip()
    if not old_text:
        return None
    if "new_text" not in raw:
        return None
    return RepairPatch(old_text=old_text, new_text=str(raw.get("new_text") or ""))


class RepairRunner:
    def __init__(self, invoke: LlmInvoke | None = None) -> None:
        self.invoke = invoke or LlmInvoke()

    def repair_once(
        self,
        recipe: RepairRecipe,
        ctx: RepairContext,
        policy: RepairPolicy,
        *,
        llm_fn: LlmFn | None = None,
    ) -> bool:
        root = Path(ctx.bundle_dir)
        model_path = root / "model.py"
        if not model_path.exists() or "model.py" not in policy.editable_paths:
            return False
        guard = ArtifactGuard(root, policy.editable_paths)
        guard.snapshot(policy.editable_paths)
        before = model_path.read_text(encoding="utf-8")
        messages = recipe.build_messages(ctx)
        try:
            raw = parse_json_response(
                self.invoke.call(
                    messages,
                    project_id=ctx.project_id,
                    module=recipe.module,
                    label=f"{recipe.label_prefix}_attempt_{ctx.attempt}",
                    llm_fn=llm_fn,
                )
            )
        except Exception:
            return False
        fixed_patch = extract_model_patch(raw)
        fixed = ""
        if fixed_patch is not None:
            count = before.count(fixed_patch.old_text)
            if count != 1:
                return False
            fixed = before.replace(fixed_patch.old_text, fixed_patch.new_text, 1)
        else:
            try:
                fixed = recipe.extract(raw)
            except Exception:
                return False
            if not fixed:
                return False
        if fixed.strip() == before.strip():
            return False
        try:
            violations = guard.write("model.py", fixed)
        except Exception:
            guard.rollback()
            return False
        if violations:
            guard.rollback()
            return False
        if ctx.project_id:
            from xagent.web.sessions import append_session_log

            append_session_log(
                ctx.project_id,
                f"LLM 修复 model.py（第 {ctx.attempt} 次）：已写入 code_bundle",
            )
        return True

    def repair_train_hook_once(
        self,
        ctx: RepairContext,
        policy: RepairPolicy,
        *,
        llm_fn: LlmFn | None = None,
    ) -> bool:
        """Repair a whitelisted train.py function when error references it."""
        import json

        root = Path(ctx.bundle_dir)
        manifest_path = root / "editable_manifest.json"
        if not manifest_path.exists() or "train.py" not in policy.editable_paths:
            return False
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        funcs = list((manifest.get("train_py") or {}).get("functions") or [])
        err = str(ctx.last_error or "")
        target = next((f for f in funcs if f in err), None)
        if not target and funcs:
            target = funcs[0]
        if not target:
            return False
        from xagent.shared.llm_coding.train_guard import BundleArtifactGuard

        guard = BundleArtifactGuard(root)
        guard.snapshot(frozenset({"model.py", "train.py"}))
        train_path = root / "train.py"
        before = train_path.read_text(encoding="utf-8")
        prompt = {
            "error": err[:8000],
            "function": target,
            "current_train_py": before[:12000],
            "rules": [f"只输出 JSON: {{\"train_hooks\": {{\"{target}\": \"...完整函数体...\"}}, \"deviation_rationale\": \"...\"}}"],
        }
        try:
            raw = parse_json_response(
                self.invoke.call(
                    [{"role": "system", "content": "修复 train.py 白名单函数"}, {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)}],
                    project_id=ctx.project_id,
                    module="m4",
                    label=f"train_hook_repair_{ctx.attempt}",
                    llm_fn=llm_fn,
                )
            )
        except Exception:
            return False
        hooks = raw.get("train_hooks") if isinstance(raw, dict) else None
        if not isinstance(hooks, dict) or target not in hooks:
            return False
        violations = guard.write_train_function(target, str(hooks[target]))
        if violations:
            guard.rollback()
            return False
        baseline = bool((ctx.extra or {}).get("baseline"))
        try:
            from xagent.models.deviation import check_deviation_budget
            from xagent.models.lineage import record_deviation
            from xagent.models.model_config import DeviationRecord

            lm, lt = guard.diff_stats()
            rationale = str(raw.get("deviation_rationale") or "")
            check_deviation_budget(lines_model=lm, lines_train=lt, level="partial_train", rationale=rationale, baseline=baseline)
            record_deviation(root, DeviationRecord(level="partial_train", files_touched=[f"train.py:{target}"], lines_changed=lt, rationale=rationale))
        except Exception:
            guard.rollback()
            return False
        if ctx.project_id:
            from xagent.web.sessions import append_session_log

            append_session_log(ctx.project_id, f"LLM 修复 train.py:{target}（第 {ctx.attempt} 次）")
        return True

    def extra_verifiers(self) -> list[Verifier]:
        cfg = _code_repair_cfg()
        if not bool(cfg.get("train_smoke_enabled", False)):
            return []
        timeout_sec = int(cfg.get("train_smoke_timeout_sec", 45))
        from xagent.shared.llm_coding.verifiers import TrainSmokeVerifier

        return [TrainSmokeVerifier(timeout_sec=timeout_sec)]

    def repair_until_valid(
        self,
        recipe: RepairRecipe,
        ctx: RepairContext,
        policy: RepairPolicy | None = None,
        *,
        llm_fn: LlmFn | None = None,
    ) -> str:
        pol = policy or repair_policy_from_config()
        if not pol.enabled:
            raise CompileRepairExhausted(ctx.last_error or "repair disabled")
        limit = pol.max_attempts
        last_error = ctx.last_error or "compile failed"
        bundle = str(Path(ctx.bundle_dir).resolve())

        for repair_idx in range(limit + 1):
            ctx.attempt = repair_idx + 1
            try:
                for verifier in recipe.verifiers:
                    verifier.check(ctx)
                return bundle
            except VerifierError as exc:
                last_error = str(exc)
                ctx.last_error = last_error
                if repair_idx >= limit:
                    break
                if ctx.project_id:
                    from xagent.web.sessions import append_session_log

                    append_session_log(
                        ctx.project_id,
                        f"模型代码报错，开始 LLM 修复（{repair_idx + 1}/{limit}）",
                    )
                if not self.repair_once(recipe, ctx, pol, llm_fn=llm_fn):
                    if not self.repair_train_hook_once(ctx, pol, llm_fn=llm_fn):
                        break
        raise CompileRepairExhausted(last_error)


def compile_and_validate_with_repair(
    dsl: ArchitectureDSL,
    task_spec: dict[str, Any],
    output_dir: str,
    *,
    project_id: str | None = None,
    skip_dry_run: bool = False,
    max_llm_repairs: int | None = None,
    llm_fn: LlmFn | None = None,
) -> str:
    from xagent.shared.llm_coding.verifiers import BundleCompileVerifier

    runner = RepairRunner()
    out, _ = write_bundle_from_dsl(dsl, task_spec, output_dir)
    policy = repair_policy_from_config()
    if max_llm_repairs is not None:
        policy = RepairPolicy(
            enabled=policy.enabled,
            max_attempts=int(max_llm_repairs),
            editable_paths=policy.editable_paths,
        )
    recipe = model_py_repair_recipe(
        verifiers=[BundleCompileVerifier(dsl, skip_dry_run=skip_dry_run)]
    )
    recipe.verifiers.extend(runner.extra_verifiers())
    ctx = RepairContext(
        bundle_dir=out,
        task_spec=task_spec,
        project_id=project_id,
    )
    return runner.repair_until_valid(recipe, ctx, policy, llm_fn=llm_fn)


def llm_repair_model_py(
    bundle_dir: str | Path,
    *,
    error_message: str,
    task_spec: dict[str, Any],
    project_id: str | None = None,
    attempt: int = 1,
    llm_fn: LlmFn | None = None,
) -> bool:
    """Single repair attempt (no verify loop). Used by zoo compile path between validates."""
    recipe = model_py_repair_recipe(verifiers=[])
    ctx = RepairContext(
        bundle_dir=bundle_dir,
        task_spec=task_spec,
        project_id=project_id,
        last_error=error_message,
        attempt=attempt,
    )
    return RepairRunner().repair_once(recipe, ctx, repair_policy_from_config(), llm_fn=llm_fn)


def repair_zoo_bundle(
    output_dir: str | Path,
    task_spec: dict[str, Any],
    *,
    project_id: str | None = None,
    skip_dry_run: bool = False,
    max_llm_repairs: int | None = None,
    llm_fn: LlmFn | None = None,
) -> str:
    from xagent.shared.llm_coding.contract_verifier import TaskContractVerifier
    from xagent.shared.llm_coding.verifiers import ZooBundleVerifier

    runner = RepairRunner()
    policy = repair_policy_from_config()
    if max_llm_repairs is not None:
        policy = RepairPolicy(
            enabled=policy.enabled,
            max_attempts=int(max_llm_repairs),
            editable_paths=policy.editable_paths,
        )
    recipe = model_py_repair_recipe(
        verifiers=[TaskContractVerifier(), ZooBundleVerifier(skip_dry_run=skip_dry_run)]
    )
    recipe.verifiers.extend(runner.extra_verifiers())
    ctx = RepairContext(
        bundle_dir=output_dir,
        task_spec=task_spec,
        project_id=project_id,
    )
    return runner.repair_until_valid(recipe, ctx, policy, llm_fn=llm_fn)
# AI Generated End
