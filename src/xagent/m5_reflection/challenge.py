# AI Generated Start
"""M5b: outer-loop task challenge."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from xagent.m1_task.task_spec import load_task_spec, revise_task_spec
from xagent.shared.llm_client import chat_completion, parse_json_response
from xagent.shared.paths import project_dir
from xagent.shared.stores import ExperimentStore
from xagent.shared.types import TaskChallenge, TaskChallengeReport


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _aggregate_experiments(project_id: str) -> dict[str, Any]:
    df = ExperimentStore().get_experiments(project_id)
    if df.empty:
        return {"count": 0, "succeeded": 0, "failed": 0, "best_score": None}
    ok = df[df["status"] == "succeeded"]
    best = None
    if not ok.empty and ok["primary_score"].notna().any():
        best = float(ok["primary_score"].max())
    failed = int(df["status"].astype(str).str.startswith("failed").sum())
    return {
        "count": len(df),
        "succeeded": len(ok),
        "failed": failed,
        "best_score": best,
        "failed_rate": failed / len(df) if len(df) else 0.0,
    }


def challenge_task(
    project_id: str,
    *,
    llm_fn: Callable[..., str] | None = None,
) -> TaskChallengeReport:
    spec = load_task_spec(project_id) or {}
    agg = _aggregate_experiments(project_id)
    prompt = {
        "task_spec": spec,
        "experiment_aggregate": agg,
        "output_schema": {
            "challenges": [{"severity": "high|medium|low", "description": "str", "suggestion": "str"}],
            "auto_fixable": "bool",
            "proposed_spec_delta": "object",
        },
    }
    messages = [
        {"role": "system", "content": "Output JSON TaskChallengeReport only."},
        {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
    ]
    raw: dict[str, Any] = {}
    try:
        # AI Generated Start
        def fn(m: list[dict[str, str]]) -> str:
            if llm_fn:
                return llm_fn(m)
            try:
                return chat_completion(m, project_id=project_id, module="m5b", label="task_challenge")
            except TypeError:
                return chat_completion(m)
        # AI Generated End

        raw = parse_json_response(fn(messages))
    except Exception:
        pass
    challenges_raw = raw.get("challenges") or []
    challenges: list[TaskChallenge] = []
    if isinstance(challenges_raw, list):
        for c in challenges_raw[:5]:
            if isinstance(c, dict):
                challenges.append(
                    TaskChallenge(
                        severity=str(c.get("severity", "medium")),
                        description=str(c.get("description", "")),
                        suggestion=str(c.get("suggestion", "")),
                    )
                )
    if not challenges and agg.get("failed_rate", 0) > 0.4:
        challenges.append(
            TaskChallenge(
                severity="high",
                description="High experiment failure rate",
                suggestion="Review forbidden features and cost function",
            )
        )
    if not challenges:
        challenges.append(
            TaskChallenge(
                severity="low",
                description="No critical issues detected",
                suggestion="Continue search or promote best model",
            )
        )
    report = TaskChallengeReport(
        challenges=challenges,
        auto_fixable=bool(raw.get("auto_fixable", False)),
        proposed_spec_delta=raw.get("proposed_spec_delta") or {},
    )
    reports = project_dir(project_id) / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    path = reports / f"task_challenge_{_utc_stamp()}.json"
    path.write_text(
        json.dumps(
            {
                "challenges": [c.__dict__ for c in report.challenges],
                "auto_fixable": report.auto_fixable,
                "proposed_spec_delta": report.proposed_spec_delta,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return report


def apply_auto_fix(project_id: str, report: TaskChallengeReport) -> dict[str, Any] | None:
    if not report.auto_fixable or not report.proposed_spec_delta:
        return None
    return revise_task_spec(project_id, report.proposed_spec_delta, source="m5b")


def load_latest_challenge_report(project_id: str) -> dict[str, Any] | None:
    """Load newest persisted M5b report for session detail / UI."""
    reports = project_dir(project_id) / "reports"
    if not reports.is_dir():
        return None
    files = sorted(reports.glob("task_challenge_*.json"), reverse=True)
    if not files:
        return None
    try:
        data = json.loads(files[0].read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(data, dict):
        return None
    data["report_path"] = str(files[0].name)
    return data


def challenge_report_to_dict(report: TaskChallengeReport) -> dict[str, Any]:
    return {
        "challenges": [c.__dict__ for c in report.challenges],
        "auto_fixable": report.auto_fixable,
        "proposed_spec_delta": report.proposed_spec_delta,
    }
# AI Generated End
