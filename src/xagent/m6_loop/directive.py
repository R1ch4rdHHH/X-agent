# AI Generated Start
"""M6: SearchDirective aggregation (M6a–M6d)."""

from __future__ import annotations

import json
from typing import Any, Callable

from xagent.m6_loop.m6b_bo import suggest_bo_params
from xagent.m6_loop.reader_hints import load_external_hints
from xagent.m6_loop.search_rounds import last_round_summary
from xagent.shared.config import load_config
from xagent.shared.json_util import dumps_json, sanitize_for_json
from xagent.shared.embedding import embed_text
from xagent.shared.llm_client import chat_completion, parse_json_response
from xagent.shared.stores import ExperimentStore, InsightStore
from xagent.shared.types import SearchDirective


class SearchBudgetExhausted(Exception):
    pass


def _directive_path(project_id: str) -> Any:
    from xagent.shared.paths import project_dir

    return project_dir(project_id) / "search_directive_seq.json"


def _next_directive_id(project_id: str) -> int:
    from xagent.shared.paths import project_dir

    path = project_dir(project_id) / "search_directive_seq.json"
    if not path.exists():
        return 1
    data = json.loads(path.read_text(encoding="utf-8"))
    return int(data.get("last_id", 0)) + 1


def _save_directive_id(project_id: str, directive_id: int) -> None:
    from xagent.shared.paths import project_dir

    path = project_dir(project_id) / "search_directive_seq.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"last_id": directive_id}), encoding="utf-8")


def _directives_log_path(project_id: str) -> Any:
    from xagent.shared.paths import project_dir

    return project_dir(project_id) / "search_directives.jsonl"


def append_directive_history(project_id: str, directive: SearchDirective) -> None:
    from dataclasses import asdict

    path = _directives_log_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    row = sanitize_for_json(asdict(directive))
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_latest_directive(project_id: str) -> dict[str, Any] | None:
    path = _directives_log_path(project_id)
    if not path.exists():
        return None
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return None
    try:
        return json.loads(lines[-1])
    except json.JSONDecodeError:
        return None


def _coerce_action_for_baseline(
    action: str,
    parent_id: str | None,
    *,
    has_baseline: bool,
) -> str:
    """有基线则禁止无 parent 的 generate_initial（产品规则 #1）。"""
    if has_baseline and action == "generate_initial" and not parent_id:
        return "mutate"
    return action


def get_next_directive(
    project_id: str,
    *,
    llm_fn: Callable[..., str] | None = None,
) -> SearchDirective:
    cfg = load_config()
    budget_total = int(cfg.get("search", {}).get("budget_total", 50))
    store = ExperimentStore()
    snap = store.rebuild_m6a_state(project_id, budget_total=budget_total)
    if snap["budget_used"] >= budget_total:
        raise SearchBudgetExhausted(f"budget {budget_total} exhausted")
    did = _next_directive_id(project_id)
    failed = snap.get("failed_experiments") or {}
    failed_total = sum(int(v) for v in failed.values())
    budget_used = int(snap.get("budget_used") or 0)
    failed_rate = failed_total / budget_used if budget_used else 0.0
    best_id = snap.get("best_experiment_id")
    from xagent.m2_meta.baseline_experiments import (
        baseline_experiments_exist,
        find_baseline_experiment_id,
    )

    baseline_id = find_baseline_experiment_id(project_id)
    has_baseline = baseline_experiments_exist(project_id)
    if baseline_id and not best_id:
        best_id = baseline_id

    if budget_used == 0 and not has_baseline:
        d = SearchDirective(
            directive_id=did,
            action="generate_initial",
            target="nn",
            count=2,
            rationale="no experiments yet",
            proposal_brief="首次生成初始神经网络架构候选",
        )
        _save_directive_id(project_id, did)
        append_directive_history(project_id, d)
        return d
    if budget_used == 0 and has_baseline:
        parent = baseline_id or best_id
        d = SearchDirective(
            directive_id=did,
            action="mutate",
            target="nn",
            count=2,
            base_experiment=parent,
            parent_experiment_id=parent,
            rationale="search from zoo baseline (round 0)",
            proposal_brief="从 Model Zoo 基线出发进行首轮搜索变异",
        )
        _save_directive_id(project_id, did)
        append_directive_history(project_id, d)
        return d

    insight_store = InsightStore()
    query = dumps_json(snap, ensure_ascii=False)[:2000]
    faiss_hits = insight_store.search_similar_insights(
        project_id, embed_text(query, config=cfg), top_k=3
    )
    semantic: dict[str, Any] = {}
    last_summary = last_round_summary(project_id)
    bo = suggest_bo_params(project_id) if budget_used > 0 else {}
    reader_hints = load_external_hints(project_id)
    review_guidance = None
    try:
        from xagent.m5_reflection.review_chat import load_review_search_guidance

        review_guidance = load_review_search_guidance(project_id)
    except Exception:
        review_guidance = None
    if budget_used > 0:
        messages = [
            {
                "role": "system",
                "content": (
                    "Output JSON SemanticAdvice: suggested_action, reasoning, count, strategy, "
                    "mutation_focus, hyperparams (lr/batch only), model_config, coding_brief, proposal_brief. "
                    "Do NOT put model structure in hyperparams.heads — use model_config instead."
                ),
            },
            {
                "role": "user",
                "content": dumps_json(
                    {
                        "snapshot": snap,
                        "insights": faiss_hits,
                        "last_round_summary": last_summary,
                        "bo_suggestion": bo,
                        "reader_hints": reader_hints,
                        "review_search_guidance": review_guidance,
                    },
                    ensure_ascii=False,
                ),
            },
        ]
        try:
            fn = llm_fn or (
                lambda m: chat_completion(
                    m, project_id=project_id, module="m6", label="search_directive"
                )
            )
            semantic = parse_json_response(fn(messages))
        except Exception:
            semantic = {}

    if review_guidance and review_guidance.get("suggested_action"):
        action = str(review_guidance["suggested_action"])
        rationale = str(review_guidance.get("rationale") or "review chat guidance")
    elif failed_rate > 0.4:
        action = "mutate" if has_baseline else "generate_initial"
        rationale = semantic.get("failure_recovery") or "high failure rate recovery"
    elif budget_total - budget_used < budget_total * 0.2:
        action = "mutate"
        rationale = "low budget — exploit best"
    else:
        action = semantic.get("suggested_action") or ("mutate" if best_id else "generate_initial")
        rationale = semantic.get("reasoning") or "default arbitration"

    hyperparams = semantic.get("hyperparams") or {}
    if review_guidance and isinstance(review_guidance.get("hyperparams"), dict):
        hp_review = dict(review_guidance["hyperparams"])
        # v2: strip structural keys mistakenly placed in hyperparams
        hp_review.pop("heads", None)
        hyperparams = {**hyperparams, **hp_review}
    model_config: dict[str, Any] = {}
    if review_guidance and isinstance(review_guidance.get("model_config"), dict):
        model_config = dict(review_guidance["model_config"])
    if semantic.get("model_config") and isinstance(semantic["model_config"], dict):
        model_config = {**model_config, **semantic["model_config"]}
    coding_brief = str(
        (review_guidance or {}).get("coding_brief")
        or semantic.get("coding_brief")
        or (review_guidance or {}).get("proposal_brief")
        or ""
    )
    if bo.get("learning_rate") is not None:
        hyperparams.setdefault("learning_rate", bo["learning_rate"])
    if bo.get("batch_size") is not None:
        hyperparams.setdefault("batch_size", bo["batch_size"])
    if not hyperparams:
        hyperparams = {"learning_rate": 0.001, "batch_size": 256}
    brief_parts = [
        str(review_guidance.get("proposal_brief") if review_guidance else ""),
        str(semantic.get("proposal_brief") or ""),
        str(rationale or ""),
        str(bo.get("bo_rationale") or ""),
    ]
    proposal_brief = " · ".join(p for p in brief_parts if p)[:300] or "继续内层架构搜索"
    mutation_focus = semantic.get("mutation_focus")
    if review_guidance and review_guidance.get("mutation_focus"):
        mutation_focus = review_guidance.get("mutation_focus")
    parent_id = best_id or baseline_id
    action = _coerce_action_for_baseline(action, parent_id, has_baseline=has_baseline)
    if has_baseline and not parent_id:
        parent_id = baseline_id
    if has_baseline and action == "generate_initial":
        action = "mutate"
    d = SearchDirective(
        directive_id=did,
        action=action,
        target="nn",
        count=int((review_guidance or {}).get("count") or semantic.get("count") or 2),
        strategy=(review_guidance or {}).get("strategy") or semantic.get("strategy") or "topological_mutation",
        mutation_focus=mutation_focus,
        base_experiment=parent_id,
        parent_experiment_id=parent_id,
        constraints={"must_include": ["BatchNorm1d"]},
        hyperparams=hyperparams,
        model_config=model_config,
        coding_brief=coding_brief[:2000] if coding_brief else "",
        rationale=str(rationale),
        proposal_brief=proposal_brief,
    )
    _save_directive_id(project_id, did)
    append_directive_history(project_id, d)
    return d
# AI Generated End
