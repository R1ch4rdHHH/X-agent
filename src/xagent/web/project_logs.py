# AI Generated Start
"""Unified project log view for the Logs tab (activity, events, experiments, LLM)."""

from __future__ import annotations

from pathlib import Path

from xagent.shared.llm_trace import list_llm_traces
from xagent.shared.paths import artifact_dir, project_dir
from xagent.shared.stores import ExperimentStore
from xagent.web.event_store import list_events
from xagent.web.sessions import read_session_log


def _tail_file(path: Path, max_lines: int) -> str:
    if not path.exists():
        return ""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(lines[-max_lines:])


def build_unified_session_log(project_id: str, *, tail_lines: int = 400) -> str:
    """Merge activity.log, mission events, recent experiment logs, and LLM trace summaries."""
    parts: list[str] = []

    activity = read_session_log(project_id, tail_lines=tail_lines)
    parts.append("========== 活动日志 (activity.log) ==========")
    parts.append(activity or "（暂无）")

    events = list_events(project_id, tail=min(60, tail_lines // 4))
    if events:
        parts.append("\n========== 任务事件 (mission_events) ==========")
        for ev in events:
            ts = ev.get("ts", "")
            section = ev.get("section", "")
            status = ev.get("status", "")
            msg = ev.get("message", "")
            parts.append(f"[{ts}] [{section}] {msg} ({status})")

    traces = list_llm_traces(project_id, tail=min(25, tail_lines // 8))
    if traces:
        parts.append("\n========== LLM 调用摘要 ==========")
        for tr in traces:
            ts = tr.get("ts", "")
            mod = tr.get("module", "")
            label = tr.get("label", "")
            summary = str(tr.get("prompt_summary") or tr.get("response_summary") or "")[:160]
            parts.append(f"[{ts}] {mod}/{label}: {summary}")

    df = ExperimentStore().get_experiments(project_id)
    if not df.empty:
        parts.append("\n========== 实验运行日志 ==========")
        sort_df = df.sort_values("created_at", ascending=False).head(5)
        for _, row in sort_df.iterrows():
            eid = str(row.get("experiment_id", ""))
            status = str(row.get("status", ""))
            runner = str(row.get("runner_type", ""))
            parts.append(f"\n--- 实验 {eid} · {runner} · {status} ---")
            log_path = artifact_dir(project_id, eid) / "logs.txt"
            chunk = _tail_file(log_path, 80)
            parts.append(chunk or "（无 logs.txt）")

    bundle_root = project_dir(project_id) / "code_bundle"
    if bundle_root.is_dir():
        parts.append("\n========== 代码包编译产物 ==========")
        for bundle in sorted(bundle_root.iterdir()):
            if not bundle.is_dir():
                continue
            struct = bundle / "model_structure.txt"
            if struct.exists():
                head = _tail_file(struct, 25)
                parts.append(f"\n--- {bundle.name}/model_structure.txt ---\n{head}")

    return "\n".join(parts)


# AI Generated End
