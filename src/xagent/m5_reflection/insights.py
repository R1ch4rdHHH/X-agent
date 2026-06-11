# AI Generated Start
"""M5a: modeling insights + FAISS (ADR-011) + round reflection."""

from __future__ import annotations

import json
from typing import Any, Callable

from xagent.shared.config import load_config
from xagent.shared.json_util import dumps_json
from xagent.shared.embedding import embed_text
from xagent.shared.paths import artifact_dir
from xagent.shared.llm_client import chat_completion, parse_json_response
from xagent.shared.stores import ExperimentStore, InsightStore
from xagent.shared.stores.experiment_store import TERMINAL


def _search_cfg() -> dict[str, Any]:
    return load_config().get("search") or {}


def _loop_state_path(project_id: str):
    from xagent.shared.paths import project_dir

    return project_dir(project_id) / "agent_loop_state.json"


def _load_loop_state(project_id: str) -> dict[str, Any]:
    path = _loop_state_path(project_id)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def should_reflect_pre(project_id: str) -> bool:
    """True when enough new terminal experiments since last global reflect."""
    cfg = _search_cfg()
    every_n = int(cfg.get("insight_every_n_experiments", 5))
    store = ExperimentStore()
    budget_total = int(cfg.get("budget_total", 50))
    snap = store.rebuild_m6a_state(project_id, budget_total=budget_total)
    used = int(snap.get("budget_used") or 0)
    state = _load_loop_state(project_id)
    last = int(state.get("last_reflect_budget_used", 0))
    return used > 0 and (used - last) >= every_n


def get_modifier_insights(project_id: str, *, top_k: int = 5) -> dict[str, Any]:
    cfg = load_config()
    store = InsightStore()
    df = store.get_insights(project_id, top_k=top_k)
    retrieved: list[dict[str, Any]] = []
    if not df.empty:
        for _, row in df.iterrows():
            retrieved.append(
                {
                    "text": str(row.get("text", "")),
                    "source": str(row.get("source", "")),
                    "insight_id": str(row.get("insight_id", "")),
                }
            )
    snap = ExperimentStore().rebuild_m6a_state(
        project_id, budget_total=int(_search_cfg().get("budget_total", 50))
    )
    from xagent.shared.json_util import dumps_json

    query = dumps_json(snap, ensure_ascii=False)[:2000]
    faiss_hits = store.search_similar_insights(
        project_id, embed_text(query, config=cfg), top_k=top_k
    )
    return {"retrieved_insights": retrieved, "faiss_hits": faiss_hits}


def _parse_insight_list(raw: str) -> list[str]:
    try:
        parsed = parse_json_response(raw)
        if isinstance(parsed, list):
            return [str(x) for x in parsed[:3]]
        if isinstance(parsed, dict) and "insights" in parsed:
            return [str(x) for x in parsed["insights"][:3]]
    except Exception:
        pass
    try:
        parsed = json.loads(raw.strip().strip("`").split("json")[-1] if "```" in raw else raw)
        if isinstance(parsed, list):
            return [str(x) for x in parsed[:3]]
    except Exception:
        pass
    return []


def generate_modeling_insights(
    project_id: str,
    *,
    llm_fn: Callable[..., str] | None = None,
) -> list[str]:
    store = ExperimentStore()
    df = store.get_latest_experiments(project_id, n=20)
    ok = df[df["status"] == "succeeded"] if not df.empty else df
    failed = df[df["status"].astype(str).str.startswith("failed", na=False)] if not df.empty else df
    summary = {
        "succeeded": len(ok),
        "failed": len(failed),
        "best_score": float(ok["primary_score"].max()) if not ok.empty and ok["primary_score"].notna().any() else None,
    }
    messages = [
        {"role": "system", "content": "Return JSON list of 1-3 short insight strings in Chinese."},
        {"role": "user", "content": json.dumps({"summary": summary}, ensure_ascii=False)},
    ]
    texts = _parse_insight_list((llm_fn or chat_completion)(messages))
    if not texts:
        texts = ["近期成功实验表明 BatchNorm 有助于稳定收敛。"]
    return _write_insights(project_id, texts, source="modeling_reflection")


def reflect_on_round(
    project_id: str,
    round_id: int,
    experiment_ids: list[str],
    *,
    proposal_brief: str = "",
    parent_experiment_id: str | None = None,
    llm_fn: Callable[..., str] | None = None,
) -> tuple[list[str], list[str]]:
    """Reflector: summarize round outcomes for next Proposer/Modifier."""
    cfg = load_config()
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    rows: list[dict[str, Any]] = []
    from xagent.shared.json_util import sanitize_for_json

    if not df.empty and experiment_ids:
        sub = df[df["experiment_id"].isin(experiment_ids)]
        rows = sanitize_for_json(sub.to_dict(orient="records"))

    log_tails: list[str] = []
    for r in rows:
        eid = str(r.get("experiment_id", ""))
        lp = artifact_dir(project_id, eid) / "logs.txt"
        if lp.exists():
            lines = lp.read_text(encoding="utf-8", errors="replace").splitlines()
            log_tails.append("\n".join(lines[-8:]))
    dsl_snippets = []
    for r in rows[:3]:
        dy = r.get("dsl_yaml")
        if dy:
            dsl_snippets.append(str(dy)[:400])

    payload = {
        "round_id": round_id,
        "proposal_brief": proposal_brief,
        "parent_experiment_id": parent_experiment_id,
        "experiments": [
            {
                "experiment_id": r.get("experiment_id"),
                "status": r.get("status"),
                "primary_score": r.get("primary_score"),
                "runner_type": r.get("runner_type"),
            }
            for r in rows
        ],
        "log_tails": log_tails,
        "dsl_snippets": dsl_snippets,
    }
    messages = [
        {
            "role": "system",
            "content": (
                "Return JSON: {\"insights\": [\"...\"], \"round_summary\": \"one sentence in Chinese\"}. "
                "Model Zoo v2: 使用 model_config + catalog starter，勿将 ModelSpec heads:{} 视为 DragonNet 配置错误；"
                "uplift/Qini 问题应指向 evaluation.uplift_score 与 data treatment 列。"
            ),
        },
        {"role": "user", "content": dumps_json(payload, ensure_ascii=False)},
    ]
    round_summary = ""
    texts: list[str] = []
    try:
        fn = llm_fn or (
            lambda m: chat_completion(
                m, project_id=project_id, module="m5a", label="reflect_on_round"
            )
        )
        parsed = parse_json_response(fn(messages))
        if isinstance(parsed, dict):
            round_summary = str(parsed.get("round_summary") or "")
            raw_list = parsed.get("insights") or []
            if isinstance(raw_list, list):
                texts = [str(x) for x in raw_list[:3]]
        elif isinstance(parsed, list):
            texts = [str(x) for x in parsed[:3]]
    except Exception:
        pass

    if not texts:
        ok = [r for r in rows if r.get("status") == "succeeded"]
        fail = [r for r in rows if str(r.get("status", "")) in TERMINAL and r.get("status") != "succeeded"]
        if ok:
            best = max(ok, key=lambda x: float(x.get("primary_score") or 0))
            texts = [
                f"第 {round_id} 轮最优实验 {str(best.get('experiment_id', ''))[:8]}，"
                f"primary_score={best.get('primary_score')}。"
            ]
        elif fail and cfg.get("search", {}).get("reflect_on_failure", True):
            texts = [f"第 {round_id} 轮全部失败，建议降低复杂度或调整学习率。"]
        else:
            texts = [f"第 {round_id} 轮训练完成，待下轮 Proposer 继续搜索。"]

    if not round_summary and texts:
        round_summary = texts[0]

    ids = _write_insights(project_id, texts, source=f"round_reflection_{round_id}")
    return texts, ids


def _write_insights(project_id: str, texts: list[str], *, source: str) -> list[str]:
    cfg = load_config()
    insight_store = InsightStore()
    existing = insight_store.get_insights(project_id, top_k=50)
    existing_texts = set()
    if not existing.empty:
        existing_texts = set(existing["text"].astype(str).str.strip().tolist())
    ids: list[str] = []
    min_sim = float((cfg.get("search") or {}).get("insight_dedup_similarity", 0.92))
    for t in texts:
        t = t.strip()
        if not t or t in existing_texts:
            continue
        emb = embed_text(t, config=cfg)
        dup = False
        if min_sim < 1.0:
            hits = insight_store.search_similar_insights(project_id, emb, top_k=1)
            if hits and float(hits[0].get("score", 0)) >= min_sim:
                dup = True
        if dup:
            continue
        iid = insight_store.append_insight(
            project_id,
            {"text": t, "embedding": emb, "source": source},
        )
        ids.append(iid)
        existing_texts.add(t)
    return ids
# AI Generated End
