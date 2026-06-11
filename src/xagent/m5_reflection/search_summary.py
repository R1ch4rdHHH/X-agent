# AI Generated Start
"""Generate a short post-search report from LLM traces."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.shared.llm_trace import list_llm_traces
from xagent.shared.paths import project_dir
from xagent.shared.stores import ExperimentStore


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def summary_path(project_id: str) -> Path:
    root = project_dir(project_id) / "reports"
    root.mkdir(parents=True, exist_ok=True)
    return root / "search_summary.json"


def load_search_summary(project_id: str) -> dict[str, Any] | None:
    path = summary_path(project_id)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _build_traces_prompt(traces: list[dict[str, Any]], *, max_chars: int = 48_000) -> str:
    blocks: list[str] = []
    total = 0
    for i, t in enumerate(traces):
        mod = t.get("module") or "?"
        label = t.get("label") or ""
        ts = t.get("ts") or ""
        prompt = t.get("prompt_summary") or ""
        messages = t.get("messages") or []
        if messages and not prompt:
            parts = []
            for m in messages[:6]:
                role = m.get("role", "?")
                content = str(m.get("content", ""))[:1200]
                parts.append(f"[{role}]\n{content}")
            prompt = "\n\n".join(parts)
        response = t.get("response_preview") or ""
        block = (
            f"### Trace {i + 1} ({ts}) · {mod} / {label}\n"
            f"**Prompt:**\n{prompt[:8000]}\n\n"
            f"**Response:**\n{response[:4000]}\n"
        )
        if total + len(block) > max_chars:
            blocks.append("…（后续 trace 已截断）\n")
            break
        blocks.append(block)
        total += len(block)
    return "\n".join(blocks)


def _experiment_digest(project_id: str) -> str:
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty:
        return "（尚无实验记录）"
    ok = df[df["status"] == "succeeded"].sort_values("created_at", ascending=False).head(12)
    lines: list[str] = []
    for _, row in ok.iterrows():
        eid = str(row.get("experiment_id", ""))[:8]
        score = row.get("primary_score")
        rnd = row.get("round_id")
        lines.append(f"- {eid}… round={rnd} score={score}")
    failed = int(df["status"].astype(str).str.startswith("failed").sum())
    lines.append(f"- 失败实验数: {failed}")
    return "\n".join(lines) if lines else "（无成功实验）"


def generate_search_summary(project_id: str, *, force: bool = False) -> dict[str, Any]:
    """Summarize search session via LLM; persist under reports/search_summary.json."""
    existing = load_search_summary(project_id)
    if existing and not force and existing.get("status") == "ready":
        return existing

    traces = list_llm_traces(project_id, tail=80)
    trace_count = len(traces)
    digest = _experiment_digest(project_id)
    if not traces:
        doc = {
            "status": "empty",
            "generated_at": _utc_iso(),
            "trace_count": 0,
            "markdown": "暂无 LLM 调用记录，无法生成搜索总结。",
            "title": "搜索总结",
        }
        summary_path(project_id).write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        return doc

    trace_blob = _build_traces_prompt(list(reversed(traces)))
    user_prompt = (
        "你是一名机器学习实验分析助手。下面是一次自动化模型搜索任务中的 LLM 调用轨迹（prompt/response）"
        "以及部分实验结果摘要。请用**简体中文**写一份**简短**的搜索总结报告（约 300–600 字），包含：\n"
        "1. 搜索目标与数据/任务背景（若能从 trace 推断）\n"
        "2. 主要尝试方向与关键决策\n"
        "3. 最佳结果与相对基线的变化（若有）\n"
        "4. 失败或风险点\n"
        "5. 建议的下一步\n\n"
        "直接输出 Markdown 正文，不要包在代码块里。\n\n"
        f"## 实验摘要\n{digest}\n\n"
        f"## LLM Traces（共 {trace_count} 条）\n{trace_blob}\n"
    )
    markdown = ""
    status = "ready"
    error = None
    try:
        from xagent.shared.llm_client import chat_completion

        markdown = chat_completion(
            [{"role": "user", "content": user_prompt}],
            project_id=project_id,
            module="m5_reflection",
            label="search_summary",
            stream_progress=False,
        ).strip()
    except Exception as exc:
        status = "failed"
        error = str(exc)
        markdown = (
            f"## 搜索总结（自动生成失败）\n\n"
            f"已收集 {trace_count} 条 LLM trace，但调用总结模型失败：{exc}\n\n"
            f"### 实验摘要\n{digest}\n"
        )

    doc = {
        "status": status,
        "generated_at": _utc_iso(),
        "trace_count": trace_count,
        "title": "搜索总结",
        "markdown": markdown,
        "error": error,
    }
    summary_path(project_id).write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    from xagent.web.sessions import append_session_log

    append_session_log(project_id, "搜索总结报告已生成" if status == "ready" else f"搜索总结生成失败: {error}")
    return doc


def maybe_generate_search_summary_after_search(project_id: str) -> None:
    """Best-effort summary after a search job completes."""
    try:
        generate_search_summary(project_id, force=True)
    except Exception:
        pass


# AI Generated End
