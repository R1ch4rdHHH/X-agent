# AI Generated Start
"""FastAPI Web layer (CP-D)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import asyncio
from dataclasses import asdict

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from xagent.m1_task.datasource import (
    export_query_to_csv,
    list_configured_datasources,
    materialize_datasource,
    resolve_connection_spec,
)
from xagent.m1_task.intent import (
    analyze_business_intent,
    confirm_business_intent,
    is_intent_completed,
    load_business_intent,
    load_intent_draft,
)
from xagent.m1_task.project import (
    bootstrap_project_data,
    create_project,
    create_project_from_dataset,
    generate_task_spec,
)
from xagent.shared.paths import project_dir
from xagent.m1_task.task_spec import load_task_spec
from xagent.m11_workflow.engine import advance_workflow, get_project_state, transition
from xagent.m5_reflection.challenge import challenge_task
from xagent.shared.types import ProjectState
from xagent.m2_meta.manifest import load_manifest
from xagent.m6_loop.agent_loop import run_one_round
from xagent.m6_loop.directive import SearchBudgetExhausted, load_latest_directive
from xagent.m6_loop.mog_graph import build_experiment_graph
from xagent.web.job_service import (
    cancel_job,
    cancel_project_jobs,
    get_active_job_for_project,
    get_job,
    start_agent_loop_run,
)
from xagent.m6_loop.inner_loop import run_inner_loop_step
from xagent.m6_loop.search_rounds import get_round, list_rounds
from xagent.shared.stores import ExperimentStore
from xagent.web.progress import get_project_progress
from xagent.shared.llm_trace import list_llm_traces
from xagent.web.sessions import (
    append_session_log,
    delete_session,
    get_session_detail,
    list_sessions,
    read_session_log,
    write_session_meta,
)
from xagent.web.ui_state import (
    clear_pending_task,
    finish_pending_task,
    is_task_locked,
    record_action,
    set_pending_task,
)
from xagent.shared.paths import artifact_dir
from xagent.m11_workflow.engine import transition as wf_transition
from xagent.web.contracts import build_action_result
from xagent.web.event_store import record_action_event
from xagent.web.routes.snapshot import install_snapshot_routes
from xagent.web.routes.static import install_spa_routes


class CreateSessionBody(BaseModel):
    display_name: str | None = None
    dataset_path: str
    model_paradigm: str | None = None
    task_family: str | None = None
    preferred_template_id: str | None = None


class CreateSessionFromDatasourceBody(BaseModel):
    datasource_id: str
    display_name: str | None = None
    table: str | None = None
    sql: str | None = None
    row_limit: int = 500_000
    model_paradigm: str | None = None
    task_family: str | None = None
    preferred_template_id: str | None = None


class CreateSessionFromDatabaseBody(BaseModel):
    display_name: str | None = None
    datasource_id: str | None = None
    url: str | None = None
    dialect: str | None = None
    host: str | None = None
    port: int | None = None
    database: str | None = None
    user: str | None = None
    password: str | None = None
    table: str | None = None
    sql: str | None = None
    row_limit: int = 500_000


class ChatBody(BaseModel):
    messages: list[dict[str, Any]] = []


class TaskSpecBody(BaseModel):
    spec: dict[str, Any]


class DatasetPathBody(BaseModel):
    dataset_path: str


class CreateSessionFromDatasetBody(BaseModel):
    dataset_path: str
    display_name: str | None = None
    kind_hint: str | None = None
    model_paradigm: str | None = None
    task_family: str | None = None
    preferred_template_id: str | None = None


class DatasetContractBody(BaseModel):
    contract: dict[str, Any]


class DatasetContractDraftBody(BaseModel):
    user_note: str = ""


class IntentAnalyzeBody(BaseModel):
    model_paradigm: str
    task_family: str
    business_goal_text: str
    preferred_template_id: str | None = None


class IntentConfirmBody(BaseModel):
    profile: dict[str, Any] | None = None


class CreateSessionFromImportBody(BaseModel):
    source_session_id: str
    display_name: str | None = None


class ReviewChatBody(BaseModel):
    message: str


class AckReviewBody(BaseModel):
    apply_draft: bool = True


class ContinueSearchBody(BaseModel):
    apply_draft: bool = True


class ConfirmReviewBody(BaseModel):
    apply_draft: bool = True


_STATIC_DIR = Path(__file__).resolve().parent / "static"
# AI Generated Start
_REACT_STATIC_DIR = _STATIC_DIR / "react"


def _spa_index_path() -> Path:
    # AI Generated Start
    react_index = _REACT_STATIC_DIR / "index.html"
    if react_index.exists():
        return react_index
    return _STATIC_DIR / "index.html"
    # AI Generated End
# AI Generated End


def create_app() -> FastAPI:
    # AI Generated Start
    app = FastAPI(title="X-Agent", version="0.1.0")
    from starlette.middleware.gzip import GZipMiddleware

    app.add_middleware(GZipMiddleware, minimum_size=512)
    # AI Generated End
    if _STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")
    # AI Generated Start
    if _REACT_STATIC_DIR.is_dir():
        app.mount("/react", StaticFiles(directory=str(_REACT_STATIC_DIR)), name="react")
        assets_dir = _REACT_STATIC_DIR / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="react-assets")
    # AI Generated End
    install_snapshot_routes(app)

    @app.get("/")
    async def spa_index() -> FileResponse:
        # AI Generated Start
        index = _spa_index_path()
        # AI Generated End
        if not index.exists():
            raise HTTPException(404, "SPA not built")
        return FileResponse(index)

    # AI Generated Start
    @app.get("/react-app")
    async def react_spa_index() -> FileResponse:
        index = _REACT_STATIC_DIR / "index.html"
        if not index.exists():
            raise HTTPException(404, "React SPA not built")
        return FileResponse(index)
    # AI Generated End

    def _session_create_extra(
        *,
        model_paradigm: str | None = None,
        task_family: str | None = None,
        preferred_template_id: str | None = None,
    ) -> dict[str, Any] | None:
        opts: dict[str, Any] = {}
        if model_paradigm and str(model_paradigm).strip():
            opts["create_model_paradigm"] = str(model_paradigm).strip()
        if task_family and str(task_family).strip():
            opts["create_task_family"] = str(task_family).strip()
        if preferred_template_id and str(preferred_template_id).strip():
            opts["create_preferred_template_id"] = str(preferred_template_id).strip()
        return opts or None

    def _bootstrap_session(
        pid: str,
        dataset_name: str,
        source: str,
        dataset_path: str,
        *,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        try:
            write_session_meta(
                pid,
                dataset_name=dataset_name,
                source=source,
                dataset_path=dataset_path,
                extra=extra,
            )
            append_session_log(pid, f"会话已创建 ({source}): {dataset_name}")
            append_session_log(pid, "数据探针分析中…")
            bootstrap_project_data(pid)
            append_session_log(pid, "数据探针完成，请完成业务意图向导")
            return get_session_detail(pid)
        except Exception as exc:
            append_session_log(pid, f"初始化失败: {exc}")
            raise HTTPException(500, f"会话初始化失败: {exc}") from exc

    @app.get("/api/sessions/{session_id}/intent")
    async def api_get_intent(session_id: str) -> dict[str, Any]:
        if not project_dir(session_id).exists():
            raise HTTPException(404, "session not found")
        return {
            "project_id": session_id,
            "intent_completed": is_intent_completed(session_id),
            "draft": load_intent_draft(session_id),
            "business_intent": load_business_intent(session_id) if is_intent_completed(session_id) else None,
            "has_task_spec": load_task_spec(session_id) is not None,
            "workflow_state": get_project_state(session_id).value,
        }

    @app.get("/api/sessions/{session_id}/llm-jobs/{job_id}")
    async def api_llm_job_status(session_id: str, job_id: str) -> dict[str, Any]:
        from xagent.web.llm_jobs import get_llm_job

        row = get_llm_job(job_id, project_id=session_id)
        if not row:
            raise HTTPException(404, "job not found")
        return {"project_id": session_id, **row}

    @app.post("/api/sessions/{session_id}/intent/analyze")
    async def api_analyze_intent(
        session_id: str,
        body: IntentAnalyzeBody,
        async_mode: bool = Query(False, alias="async"),
    ) -> dict[str, Any]:
        if not project_dir(session_id).exists():
            raise HTTPException(404, "session not found")
        # AI Generated Start
        from xagent.shared.llm_progress import clear_llm_activity

        set_pending_task(
            session_id,
            "create_session",
            phase="llm",
            label="LLM 分析业务意图中…",
        )
        append_session_log(session_id, "正在进行 LLM 对话：业务意图分析")

        def _run_analyze() -> dict[str, Any]:
            draft = analyze_business_intent(
                session_id,
                model_paradigm=body.model_paradigm.strip(),
                task_family=body.task_family.strip(),
                business_goal_text=body.business_goal_text.strip(),
                preferred_template_id=(body.preferred_template_id or "").strip() or None,
            )
            append_session_log(session_id, "LLM 业务意图分析完成（待确认）")
            return {"project_id": session_id, "draft": draft}

        def _run_with_cleanup() -> dict[str, Any]:
            try:
                return _run_analyze()
            finally:
                clear_llm_activity(session_id)
                clear_pending_task(session_id)

        if async_mode:
            from xagent.web.llm_jobs import submit_llm_job

            job_id = submit_llm_job(session_id, "intent_analyze", _run_with_cleanup)
            return {"project_id": session_id, "job_id": job_id, "status": "running", "async": True}
        # AI Generated End
        try:
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(None, _run_with_cleanup)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.put("/api/sessions/{session_id}/intent")
    async def api_confirm_intent(session_id: str, body: IntentConfirmBody) -> dict[str, Any]:
        if not project_dir(session_id).exists():
            raise HTTPException(404, "session not found")
        try:
            profile = confirm_business_intent(session_id, body.profile)
            append_session_log(session_id, "业务意图已确认")
            return {"project_id": session_id, "business_intent": profile, "intent_completed": True}
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/api/sessions/{session_id}/task-spec/generate")
    async def api_generate_task_spec(
        session_id: str,
        async_mode: bool = Query(False, alias="async"),
    ) -> dict[str, Any]:
        if not project_dir(session_id).exists():
            raise HTTPException(404, "session not found")
        if not is_intent_completed(session_id):
            raise HTTPException(400, "请先确认业务意图")
        # AI Generated Start
        from xagent.shared.llm_progress import clear_llm_activity

        existing = load_task_spec(session_id)
        if existing:
            state = get_project_state(session_id)
            if state in (ProjectState.TASK_DEFINE, ProjectState.AWAITING_INTENT):
                from xagent.m11_workflow.engine import _enter_manifest

                _enter_manifest(session_id, reason="task_spec already present")
            clear_llm_activity(session_id)
            clear_pending_task(session_id)
            return {
                "project_id": session_id,
                "task_spec": existing,
                "workflow_state": get_project_state(session_id).value,
                "already_exists": True,
            }

        set_pending_task(
            session_id,
            "create_session",
            phase="llm",
            label="LLM 生成 Task Spec 中…",
        )
        append_session_log(session_id, "正在进行 LLM 对话：生成 Task Spec")

        def _run_spec() -> dict[str, Any]:
            spec = generate_task_spec(session_id)
            append_session_log(session_id, "Task Spec 已生成")
            return {
                "project_id": session_id,
                "task_spec": spec,
                "workflow_state": get_project_state(session_id).value,
            }

        def _run_spec_cleanup() -> dict[str, Any]:
            try:
                return _run_spec()
            finally:
                clear_llm_activity(session_id)
                clear_pending_task(session_id)

        if async_mode:
            from xagent.web.llm_jobs import submit_llm_job

            job_id = submit_llm_job(session_id, "task_spec_generate", _run_spec_cleanup)
            return {"project_id": session_id, "job_id": job_id, "status": "running", "async": True}
        # AI Generated End
        try:
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(None, _run_spec_cleanup)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    # AI Generated Start
    @app.get("/api/sessions/{session_id}/llm-activity")
    async def api_session_llm_activity(session_id: str) -> dict[str, Any]:
        if not project_dir(session_id).exists():
            raise HTTPException(404, "session not found")
        from xagent.shared.llm_progress import get_llm_activity

        activity = get_llm_activity(session_id)
        pending = None
        try:
            from xagent.web.ui_state import reconcile_pending_task

            pending = reconcile_pending_task(session_id)
        except Exception:
            pending = None
        return {
            "session_id": session_id,
            "active": bool(activity and activity.get("status") == "thinking"),
            "activity": activity,
            "pending_task": pending,
        }
    # AI Generated End

    @app.get("/api/datasources")
    async def api_list_datasources() -> dict[str, Any]:
        return {"datasources": list_configured_datasources()}

    @app.get("/api/sessions")
    async def api_list_sessions() -> dict[str, Any]:
        return list_sessions()

    @app.get("/api/sessions/importable")
    async def api_list_importable_sessions() -> dict[str, Any]:
        from xagent.web.session_import import list_importable_sessions

        return {"sessions": list_importable_sessions()}

    @app.post("/api/sessions/from-import")
    async def api_create_session_from_import(body: CreateSessionFromImportBody) -> dict[str, Any]:
        from xagent.web.session_import import create_session_from_import

        try:
            return create_session_from_import(
                body.source_session_id.strip(),
                display_name=body.display_name,
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        except Exception as exc:
            raise HTTPException(500, f"导入失败: {exc}") from exc

    @app.get("/api/sessions/{session_id}")
    async def api_session_detail(session_id: str) -> dict[str, Any]:
        try:
            return get_session_detail(session_id)
        except FileNotFoundError:
            raise HTTPException(404, "session not found") from None

    @app.delete("/api/sessions/{session_id}")
    async def api_delete_session(session_id: str) -> dict[str, str]:
        try:
            delete_session(session_id)
        except FileNotFoundError:
            raise HTTPException(404, "session not found") from None
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {"session_id": session_id, "status": "deleted"}

    @app.get("/api/sessions/{session_id}/llm-traces")
    async def api_session_llm_traces(session_id: str, tail: int = 40) -> dict[str, Any]:
        if not project_dir(session_id).exists():
            raise HTTPException(404, "session not found")
        return {"session_id": session_id, "traces": list_llm_traces(session_id, tail=tail)}

    @app.get("/api/sessions/{session_id}/logs")
    async def api_session_logs(session_id: str, tail: int = 300, unified: bool = True) -> dict[str, str]:
        if not project_dir(session_id).exists():
            raise HTTPException(404, "session not found")
        if unified:
            from xagent.web.project_logs import build_unified_session_log

            log_text = build_unified_session_log(session_id, tail_lines=tail)
        else:
            log_text = read_session_log(session_id, tail_lines=tail)
        return {"session_id": session_id, "log": log_text}

    @app.get("/api/sessions/{session_id}/runs/{run_id}/logs")
    async def api_run_logs(
        session_id: str,
        run_id: str,
        offset: int = 0,
        full: bool = False,
    ) -> dict[str, Any]:
        from xagent.m8_sandbox.stream_runner import read_run_progress
        from xagent.shared.stores.experiment_store import TERMINAL

        log_path = artifact_dir(session_id, run_id) / "logs.txt"
        text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
        end = len(text)
        chunk = text if full or offset <= 0 else (text[offset:] if offset < end else "")
        from xagent.web.experiment_cache import get_experiments_df

        df = get_experiments_df(session_id)
        done = True
        if not df.empty:
            row = df[df["experiment_id"] == run_id]
            if not row.empty:
                done = str(row.iloc[0].get("status", "")) in TERMINAL
        return {
            "session_id": session_id,
            "run_id": run_id,
            "log": chunk,
            "offset": end,
            "done": done,
            "progress": read_run_progress(artifact_dir(session_id, run_id)),
        }

    @app.get("/api/sessions/{session_id}/runs/{run_id}/progress")
    async def api_run_progress(session_id: str, run_id: str) -> dict[str, Any]:
        from xagent.m8_sandbox.stream_runner import read_run_progress

        if not artifact_dir(session_id, run_id).exists():
            raise HTTPException(404, "run not found")
        return {
            "session_id": session_id,
            "run_id": run_id,
            "progress": read_run_progress(artifact_dir(session_id, run_id)),
        }

    @app.get("/api/sessions/{session_id}/runs/{run_id}/training-code")
    async def api_run_training_code(session_id: str, run_id: str) -> dict[str, Any]:
        from xagent.web.training_code import get_training_code_payload

        if not project_dir(session_id).exists():
            raise HTTPException(404, "session not found")
        try:
            return get_training_code_payload(session_id, run_id)
        except LookupError as exc:
            raise HTTPException(404, "run not found") from exc

    @app.post("/api/sessions")
    async def api_create_session(
        file: UploadFile = File(...),
        display_name: str | None = Form(None),
        model_paradigm: str | None = Form(None),
        task_family: str | None = Form(None),
        preferred_template_id: str | None = Form(None),
    ) -> dict[str, Any]:
        tmp = Path("/tmp") / f"xagent_upload_{file.filename}"
        with tmp.open("wb") as f:
            shutil.copyfileobj(file.file, f)
        pid = create_project([], str(tmp))
        name = (display_name or "").strip() or (file.filename or "dataset")
        extra = _session_create_extra(
            model_paradigm=model_paradigm,
            task_family=task_family,
            preferred_template_id=preferred_template_id,
        )
        return _bootstrap_session(pid, name, "upload", str(tmp), extra=extra)

    @app.post("/api/sessions/from-datasource")
    async def api_create_session_from_datasource(
        body: CreateSessionFromDatasourceBody,
    ) -> dict[str, Any]:
        try:
            path, meta, kind = materialize_datasource(
                body.datasource_id,
                table=body.table,
                sql=body.sql,
                row_limit=body.row_limit,
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        except Exception as exc:
            raise HTTPException(500, f"读取数据源失败: {exc}") from exc
        pid = create_project([], str(path))
        label = (body.display_name or "").strip() or body.datasource_id
        source = "datasource_file" if kind == "file" else "datasource_db"
        extra = {"datasource_id": body.datasource_id, **meta}
        create_opts = _session_create_extra(
            model_paradigm=body.model_paradigm,
            task_family=body.task_family,
            preferred_template_id=body.preferred_template_id,
        )
        if create_opts:
            extra = {**extra, **create_opts}
        return _bootstrap_session(pid, label, source, str(path), extra=extra)

    @app.post("/api/sessions/from-path")
    async def api_create_session_from_path(body: CreateSessionBody) -> dict[str, Any]:
        path = Path(body.dataset_path).expanduser().resolve()
        if not path.exists():
            raise HTTPException(404, f"path not found: {path}")
        extra = _session_create_extra(
            model_paradigm=body.model_paradigm,
            task_family=body.task_family,
            preferred_template_id=body.preferred_template_id,
        )
        if path.is_dir():
            pid = create_project_from_dataset([], str(path), display_name=body.display_name or "")
            name = (body.display_name or "").strip() or path.name
            return _bootstrap_session(pid, name, "dataset_dir", str(path), extra=extra)
        pid = create_project([], str(path))
        name = (body.display_name or "").strip() or path.name
        return _bootstrap_session(pid, name, "local_path", str(path), extra=extra)

    @app.post("/api/sessions/from-dataset")
    async def api_create_session_from_dataset(body: CreateSessionFromDatasetBody) -> dict[str, Any]:
        path = Path(body.dataset_path).expanduser().resolve()
        if not path.exists():
            raise HTTPException(404, f"path not found: {path}")
        pid = create_project_from_dataset([], str(path), display_name=body.display_name or "")
        name = (body.display_name or "").strip() or path.name
        extra = _session_create_extra(
            model_paradigm=body.model_paradigm,
            task_family=body.task_family,
            preferred_template_id=body.preferred_template_id,
        )
        return _bootstrap_session(pid, name, "dataset_dir", str(path), extra=extra)

    @app.get("/api/projects/{project_id}/dataset/profile")
    async def api_dataset_profile(project_id: str) -> dict[str, Any]:
        from xagent.dataset.profile.scan import load_layout
        from xagent.dataset.registry import load_source

        layout = load_layout(project_id)
        if not layout:
            raise HTTPException(404, "dataset profile missing")
        return {"layout": layout, "source": load_source(project_id)}

    @app.get("/api/projects/{project_id}/dataset/contract")
    async def api_get_dataset_contract(project_id: str) -> dict[str, Any]:
        from xagent.dataset.contract import load_contract

        contract = load_contract(project_id)
        if not contract:
            raise HTTPException(404, "contract missing")
        return {"contract": contract}

    @app.put("/api/projects/{project_id}/dataset/contract")
    async def api_put_dataset_contract(project_id: str, body: DatasetContractBody) -> dict[str, str]:
        from xagent.dataset.contract import write_contract

        write_contract(project_id, body.contract)
        return {"status": "ok"}

    @app.post("/api/projects/{project_id}/dataset/contract/draft")
    async def api_draft_dataset_contract(
        project_id: str, body: DatasetContractDraftBody
    ) -> dict[str, Any]:
        from xagent.dataset.llm_draft import draft_contract_with_llm

        try:
            return draft_contract_with_llm(project_id, user_note=body.user_note)
        except FileNotFoundError:
            raise HTTPException(404, "project not found") from None
        except Exception as exc:
            raise HTTPException(500, str(exc)) from exc

    @app.post("/api/projects/{project_id}/dataset/contract/validate")
    async def api_validate_dataset_contract(project_id: str) -> dict[str, Any]:
        from xagent.dataset.validate import validate_contract_batch

        try:
            return validate_contract_batch(project_id)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @app.post("/api/projects/{project_id}/dataset/contract/generate-loader")
    async def api_generate_dataset_loader(project_id: str, body: DatasetContractBody) -> dict[str, Any]:
        from xagent.dataset.llm_draft import generate_custom_loader_code

        try:
            code = generate_custom_loader_code(project_id, body.contract)
            return {"status": "ok", "code_preview": code[:2000]}
        except Exception as exc:
            raise HTTPException(500, str(exc)) from exc

    @app.post("/api/sessions/from-database")
    async def api_create_session_from_database(body: CreateSessionFromDatabaseBody) -> dict[str, Any]:
        try:
            conn = resolve_connection_spec(
                datasource_id=body.datasource_id,
                url=body.url,
                dialect=body.dialect,
                host=body.host,
                port=body.port,
                database=body.database,
                user=body.user,
                password=body.password,
            )
            table = (body.table or "").strip() or None
            sql = (body.sql or "").strip() or None
            if not table and not sql and body.datasource_id:
                from xagent.shared.config import load_config

                raw = (load_config().get("datasources") or {}).get(body.datasource_id) or {}
                if isinstance(raw, dict) and raw.get("default_table"):
                    table = str(raw["default_table"])
            if not table and not sql:
                raise ValueError("请填写表名、SELECT 语句，或在 config.yaml 中设置 default_table")
            csv_path, fetch_meta = export_query_to_csv(
                conn, table=table, sql=sql, row_limit=body.row_limit
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        except Exception as exc:
            raise HTTPException(500, f"数据库读取失败: {exc}") from exc
        pid = create_project([], str(csv_path))
        label = (body.display_name or "").strip() or body.datasource_id or table or "database"
        extra = {
            "datasource_id": body.datasource_id,
            "db_table": table,
            "db_rows": fetch_meta.get("rows"),
            "db_query_preview": fetch_meta.get("query_preview"),
        }
        return _bootstrap_session(pid, label, "database", str(csv_path), extra=extra)

    @app.post("/api/projects")
    async def api_create_project(file: UploadFile = File(...)) -> dict[str, str]:
        tmp = Path("/tmp") / f"xagent_upload_{file.filename}"
        with tmp.open("wb") as f:
            shutil.copyfileobj(file.file, f)
        pid = create_project([], str(tmp))
        write_session_meta(pid, dataset_name=file.filename or "", source="upload", dataset_path=str(tmp))
        return {"project_id": pid, "source": "upload", "dataset_path": str(tmp)}

    @app.post("/api/projects/from-path")
    async def api_create_project_from_path(body: DatasetPathBody) -> dict[str, str]:
        path = Path(body.dataset_path).expanduser().resolve()
        if not path.is_file():
            raise HTTPException(404, f"file not found: {path}")
        pid = create_project([], str(path))
        return {"project_id": pid, "source": "local_path", "dataset_path": str(path)}

    @app.post("/api/projects/{project_id}/chat")
    async def api_chat(project_id: str, body: ChatBody) -> dict[str, str]:
        return {"project_id": project_id, "status": "ok"}

    @app.post("/api/projects/{project_id}/finalize-spec")
    async def api_finalize_spec(project_id: str) -> dict[str, Any]:
        try:
            if not is_intent_completed(project_id):
                raise HTTPException(400, "请先确认业务意图")
            spec = generate_task_spec(project_id)
        except FileNotFoundError:
            raise HTTPException(404, "project not found") from None
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {"project_id": project_id, "task_spec": spec}

    @app.get("/api/projects/{project_id}/task_spec")
    async def api_get_task_spec(project_id: str) -> dict[str, Any]:
        spec = load_task_spec(project_id)
        if not spec:
            raise HTTPException(404, "task_spec missing")
        return spec

    @app.put("/api/projects/{project_id}/task_spec")
    async def api_put_task_spec(project_id: str, body: TaskSpecBody) -> dict[str, str]:
        from xagent.m1_task.task_spec import write_task_spec

        write_task_spec(project_id, body.spec)
        return {"status": "ok"}

    @app.get("/api/projects/{project_id}/experiments")
    async def api_list_experiments(project_id: str) -> dict[str, Any]:
        df = ExperimentStore().get_experiments(project_id)
        rows = df.to_dict(orient="records") if not df.empty else []
        return {"project_id": project_id, "experiments": rows}

    @app.get("/api/projects/{project_id}/experiments/{eid}")
    async def api_get_experiment(project_id: str, eid: str) -> dict[str, Any]:
        df = ExperimentStore().get_experiments(project_id)
        if df.empty:
            raise HTTPException(404, "not found")
        row = df[df["experiment_id"] == eid]
        if row.empty:
            raise HTTPException(404, "not found")
        return row.iloc[0].to_dict()

    @app.post("/api/projects/{project_id}/finish-search")
    async def api_finish_search(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        state = get_project_state(project_id)
        if state not in (ProjectState.SEARCHING, ProjectState.OPTIMIZING):
            raise HTTPException(400, "当前不在内层搜索阶段，无法结束搜索")
        from xagent.web.baseline_jobs import release_baseline_worker

        release_baseline_worker(project_id)
        clear_pending_task(project_id)
        cancel_project_jobs(project_id)
        before = state
        from xagent.m11_workflow.engine import finish_inner_search

        after = finish_inner_search(project_id)
        append_session_log(project_id, f"用户结束内层搜索：{before.value} → {after.value}")
        record_action(project_id, "finish_search", detail=after.value)
        from xagent.m5_reflection.search_summary import maybe_generate_search_summary_after_search

        maybe_generate_search_summary_after_search(project_id)
        return {
            "project_id": project_id,
            "state": after.value,
            "previous": before.value,
        }

    @app.post("/api/projects/{project_id}/run-search")
    async def api_run_search(project_id: str) -> dict[str, Any]:
        # AI Generated Start
        from xagent.web.round_review import ReviewAccessError, assert_search_allowed

        state = get_project_state(project_id)
        try:
            assert_search_allowed(project_id, state)
        except ReviewAccessError as e:
            raise HTTPException(e.status, e.detail) from None
        if is_task_locked(project_id):
            raise HTTPException(409, "已有任务进行中，请等待完成后再操作")
        state = _ensure_searching(project_id)
        if state != ProjectState.SEARCHING:
            return {
                "project_id": project_id,
                "state": state.value,
                "note": "not searching yet",
                "action_result": build_action_result(
                    project_id,
                    "run_search",
                    status="blocked",
                    visible_message="当前状态尚未进入搜索阶段",
                ),
            }
        job_id = start_agent_loop_run(project_id, max_rounds=1)
        append_session_log(project_id, f"单轮搜索已进入后台队列，job={job_id[:8]}")
        return {
            "project_id": project_id,
            "state": state.value,
            "job_id": job_id,
            "status": "queued",
            "action_result": build_action_result(
                project_id,
                "run_search",
                status="queued",
                job_id=job_id,
                visible_message="单轮搜索已启动，可在 Workbench 观察进度",
                section_progress={"id": "search", "status": "running"},
            ),
        }
        # AI Generated End

    def _ensure_searching(project_id: str) -> ProjectState:
        state = get_project_state(project_id)
        if state == ProjectState.INIT:
            advance_workflow(project_id)
        for _ in range(5):
            state = advance_workflow(project_id)
            if state == ProjectState.SEARCHING:
                return state
        return get_project_state(project_id)

    @app.get("/api/projects/{project_id}/manifest")
    async def api_manifest(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        from xagent.m2_meta.manifest import load_manifest

        manifest = load_manifest(project_id)
        if not manifest:
            raise HTTPException(
                404,
                "manifest not found: 需要 Task Spec；请在 Task Spec 完成后点击「生成 Manifest」",
            )
        return {"project_id": project_id, "manifest": manifest}

    @app.post("/api/projects/{project_id}/manifest/generate")
    async def api_generate_manifest(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        from xagent.m11_workflow.engine import _enter_manifest

        try:
            _enter_manifest(project_id, reason="user generate manifest")
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        from xagent.m2_meta.manifest import load_manifest

        manifest = load_manifest(project_id)
        return {"project_id": project_id, "manifest": manifest, "workflow_state": get_project_state(project_id).value}

    @app.get("/api/projects/{project_id}/baselines")
    async def api_baselines(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        from xagent.m2_meta.baselines import load_baselines_list

        return {"project_id": project_id, "baselines": load_baselines_list(project_id)}

    @app.post("/api/projects/{project_id}/baselines/generate")
    async def api_generate_baselines(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        from xagent.m2_meta.baselines import ensure_baselines_for_project

        try:
            baselines = ensure_baselines_for_project(project_id)
        except FileNotFoundError as exc:
            raise HTTPException(404, str(exc)) from exc
        return {"project_id": project_id, "baselines": baselines}

    @app.post("/api/projects/{project_id}/baselines/retry")
    async def api_retry_baselines(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        if get_project_state(project_id) != ProjectState.BASELINING:
            raise HTTPException(400, "当前不在基线阶段，无法重试")
        if is_task_locked(project_id):
            raise HTTPException(409, "已有任务进行中，请稍后再试")
        from xagent.m2_meta.baselines import load_plan
        from xagent.web.baseline_jobs import ensure_baseline_run, is_baseline_running
        from xagent.web.progress import _baselines_done

        plan = load_plan(project_id)
        if not plan or not plan.get("baselines"):
            raise HTTPException(400, "无基线计划")
        if _baselines_done(project_id, plan):
            raise HTTPException(400, "基线已全部成功，请使用「基线完成后推进」")
        append_session_log(project_id, "用户触发基线重试")
        started = ensure_baseline_run(project_id)
        if started or is_baseline_running(project_id):
            set_pending_task(
                project_id,
                "baselining",
                phase="baselining",
                label="基线实验重试中…",
            )
        progress = get_project_progress(project_id)
        return {
            "project_id": project_id,
            "started": started,
            "baseline_running": progress.get("baseline_running", False),
            "baselines": progress.get("baselines"),
        }

    @app.get("/api/projects/{project_id}/directives/latest")
    async def api_directive_latest(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        directive = load_latest_directive(project_id)
        if not directive:
            raise HTTPException(404, "no directive yet")
        return {"project_id": project_id, "directive": directive}

    @app.get("/api/projects/{project_id}/experiment-graph")
    async def api_experiment_graph(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        return {"project_id": project_id, **build_experiment_graph(project_id)}

    @app.post("/api/projects/{project_id}/agent-loop/step")
    async def api_agent_loop_step(project_id: str) -> dict[str, Any]:
        # AI Generated Start
        from xagent.web.round_review import ReviewAccessError, assert_search_allowed

        state = get_project_state(project_id)
        try:
            assert_search_allowed(project_id, state)
        except ReviewAccessError as e:
            raise HTTPException(e.status, e.detail) from None
        if is_task_locked(project_id):
            raise HTTPException(409, "已有任务进行中，请等待完成后再操作")
        state = _ensure_searching(project_id)
        if state != ProjectState.SEARCHING:
            return {"project_id": project_id, "state": state.value, "note": "not searching yet"}
        job_id = start_agent_loop_run(project_id, max_rounds=1)
        append_session_log(project_id, f"单轮 Agent Loop 已进入后台队列，job={job_id[:8]}")
        return {"project_id": project_id, "state": state.value, "job_id": job_id, "status": "queued"}
        # AI Generated End

    @app.post("/api/projects/{project_id}/agent-loop/run")
    async def api_agent_loop_run(project_id: str, max_rounds: int = 5) -> dict[str, Any]:
        from xagent.web.round_review import ReviewAccessError, assert_search_allowed

        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        state = get_project_state(project_id)
        try:
            assert_search_allowed(project_id, state)
        except ReviewAccessError as e:
            raise HTTPException(e.status, e.detail) from None
        if is_task_locked(project_id):
            raise HTTPException(409, "已有任务进行中，请等待完成后再操作")
        state = _ensure_searching(project_id)
        if state != ProjectState.SEARCHING:
            return {"project_id": project_id, "state": state.value, "note": "not searching yet"}
        job_id = start_agent_loop_run(
            project_id,
            max_rounds=max(1, min(max_rounds, 20)),
        )
        append_session_log(
            project_id,
            f"后台自动搜索已启动（最多 {max(1, min(max_rounds, 20))} 轮），job={job_id[:8]}",
        )
        return {
            "project_id": project_id,
            "state": state.value,
            "job_id": job_id,
            "status": "queued",
            "action_result": build_action_result(
                project_id,
                "auto_search",
                status="queued",
                job_id=job_id,
                visible_message="后台自动搜索已启动，可在 Workbench 观察轮次进度",
                section_progress={"id": "search", "status": "running"},
            ),
        }

    @app.get("/api/projects/{project_id}/agent-loop/jobs/{job_id}")
    async def api_agent_loop_job(project_id: str, job_id: str) -> dict[str, Any]:
        job = get_job(job_id, project_id=project_id)
        if not job or job.get("project_id") != project_id:
            raise HTTPException(404, "job not found")
        return job

    @app.get("/api/projects/{project_id}/agent-loop/jobs/active")
    async def api_agent_loop_job_active(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        return {"project_id": project_id, "job": get_active_job_for_project(project_id)}

    @app.post("/api/projects/{project_id}/agent-loop/jobs/{job_id}/cancel")
    async def api_agent_loop_job_cancel(project_id: str, job_id: str) -> dict[str, Any]:
        job = get_job(job_id, project_id=project_id)
        if not job or job.get("project_id") != project_id:
            raise HTTPException(404, "job not found")
        if not cancel_job(job_id, project_id=project_id):
            raise HTTPException(400, "job cannot be cancelled")
        clear_pending_task(project_id)
        append_session_log(project_id, f"用户停止自动搜索 job={job_id[:8]}")
        record_action(project_id, "cancel_search", detail=job_id[:8])
        out = get_job(job_id, project_id=project_id) or {"job_id": job_id, "status": "cancelled"}
        return {"project_id": project_id, "job": out}

    @app.post("/api/projects/{project_id}/tasks/cancel")
    async def api_cancel_project_task(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        from xagent.web.baseline_jobs import release_baseline_worker

        cancelled = cancel_project_jobs(project_id)
        release_baseline_worker(project_id)
        from xagent.shared.llm_progress import clear_llm_activity

        clear_llm_activity(project_id)
        clear_pending_task(project_id)
        append_session_log(project_id, "用户停止当前任务")
        record_action(project_id, "cancel_task", detail=f"jobs={len(cancelled)}")
        store = ExperimentStore()
        df = store.get_experiments(project_id)
        active = 0
        if not df.empty:
            active = int(df["status"].isin(["queued", "running"]).sum())
        return {
            "project_id": project_id,
            "cancelled_jobs": cancelled,
            "experiments_still_active": active,
        }

    @app.get("/api/projects/{project_id}/agent-loop/rounds")
    async def api_agent_loop_rounds(project_id: str, tail: int = 50) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        return {"project_id": project_id, "rounds": list_rounds(project_id, tail=tail)}

    @app.get("/api/projects/{project_id}/agent-loop/rounds/{round_id}")
    async def api_agent_loop_round_detail(project_id: str, round_id: int) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        row = get_round(project_id, round_id)
        if not row:
            raise HTTPException(404, "round not found")
        return {"project_id": project_id, "round": row}

    @app.get("/api/projects/{project_id}/state")
    async def api_state(project_id: str) -> dict[str, str]:
        return {"project_id": project_id, "state": get_project_state(project_id).value}

    @app.get("/api/projects/{project_id}/progress")
    async def api_progress(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        return get_project_progress(project_id)

    @app.post("/api/projects/{project_id}/advance")
    async def api_advance_workflow(project_id: str) -> dict[str, Any]:
        if is_task_locked(project_id):
            raise HTTPException(409, "已有任务进行中，请等待完成后再操作")
        before = get_project_state(project_id)
        label = "推进工作流"
        if before == ProjectState.TASK_DEFINE:
            label = "生成 Manifest"
        elif before == ProjectState.MANIFEST_READY:
            label = "生成基线计划并启动训练"
        elif before == ProjectState.BASELINING:
            label = "基线完成后推进"
        if before == ProjectState.BASELINING:
            phase = "baselining"
        elif before == ProjectState.MANIFEST_READY:
            phase = "manifest"
        elif before == ProjectState.TASK_DEFINE:
            phase = "llm"
        else:
            phase = "llm"
        set_pending_task(project_id, "advance", phase=phase, label=label)
        record_action_event(
            project_id,
            "advance",
            status="started",
            section="workflow",
            message=label,
            detail={"from_state": before.value, "phase": phase},
        )
        try:
            from xagent.m2_meta.baselines import ensure_baselines_normalized
            from xagent.m2_meta.manifest import ensure_manifest_normalized

            if before in (ProjectState.BASELINING, ProjectState.MANIFEST_READY):
                _m, repaired = ensure_manifest_normalized(project_id)
                if repaired:
                    append_session_log(project_id, "Manifest 元数据已自动规范化")
                _bl, bl_repaired = ensure_baselines_normalized(project_id)
                if bl_repaired:
                    append_session_log(project_id, "基线计划已自动修复")
            try:
                after = advance_workflow(project_id)
            except ValueError as exc:
                clear_pending_task(project_id)
                raise HTTPException(400, str(exc)) from exc
            if after != before:
                append_session_log(project_id, f"工作流: {before.value} → {after.value}")
            record_action(project_id, "advance", detail=f"{before.value} → {after.value}")
            progress = get_project_progress(project_id)
            active = int(progress.get("experiments", {}).get("active") or 0)
            bl = progress.get("baselines") or {}
            bl_done = int(bl.get("total") or 0) > 0 and int(bl.get("done") or 0) >= int(bl.get("total") or 0)
            from xagent.web.baseline_jobs import ensure_baseline_run, is_baseline_running

            if bl_done and after == ProjectState.BASELINING:
                after = advance_workflow(project_id)
                if after != before:
                    append_session_log(project_id, f"工作流: {before.value} → {after.value}")
                progress = get_project_progress(project_id)
                clear_pending_task(project_id)
            elif after == ProjectState.BASELINING:
                running = bool(progress.get("baseline_running") or is_baseline_running(project_id))
                if running or active > 0:
                    set_pending_task(
                        project_id,
                        "baselining",
                        phase="baselining",
                        label=progress.get("current_task", {}).get("label", "基线实验进行中…"),
                    )
                    if active > 0:
                        finish_pending_task(project_id)
                else:
                    clear_pending_task(project_id)
            elif active > 0:
                finish_pending_task(project_id)
            else:
                clear_pending_task(project_id)
            return {
                "project_id": project_id,
                "state": after.value,
                "previous": before.value,
                "baselines": bl,
                "baseline_running": progress.get("baseline_running", False),
                "action_result": build_action_result(
                    project_id,
                    "advance",
                    status="accepted",
                    visible_message=f"工作流已推进：{before.value} → {after.value}",
                    section_progress={"phase": phase},
                ),
            }
        except ValueError as exc:
            clear_pending_task(project_id)
            record_action_event(project_id, "advance", status="failed", section="workflow", message=str(exc))
            raise HTTPException(400, str(exc)) from exc
        except FileNotFoundError as exc:
            clear_pending_task(project_id)
            record_action_event(project_id, "advance", status="failed", section="workflow", message=str(exc))
            raise HTTPException(400, str(exc)) from exc
        except Exception as exc:
            from xagent.m4_codegen.compile import CompileError

            clear_pending_task(project_id)
            record_action_event(project_id, "advance", status="failed", section="workflow", message=str(exc))
            if isinstance(exc, CompileError):
                raise HTTPException(400, f"代码编译失败: {exc}") from exc
            raise

    @app.get("/api/projects/{project_id}/challenge/latest")
    async def api_challenge_latest(project_id: str) -> dict[str, Any]:
        from xagent.m5_reflection.challenge import load_latest_challenge_report

        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        data = load_latest_challenge_report(project_id)
        if not data:
            raise HTTPException(404, "no challenge report yet")
        return {"project_id": project_id, **data}

    @app.post("/api/projects/{project_id}/challenge")
    async def api_challenge(project_id: str) -> dict[str, Any]:
        from xagent.m5_reflection.challenge import challenge_report_to_dict

        report = challenge_task(project_id)
        transition(
            project_id,
            ProjectState.TASK_REVIEW,
            "manual challenge",
            force_task_review=True,
            challenge_done=True,
            challenge_report=True,
        )
        from xagent.m5_reflection.review_chat import ensure_review_session

        out = {"project_id": project_id, **challenge_report_to_dict(report)}
        ensure_review_session(project_id, refresh_challenge=True)
        return out

    def _guard_review_access(project_id: str) -> ProjectState:
        from xagent.web.round_review import ReviewAccessError, assert_review_chat_allowed

        wf = get_project_state(project_id)
        try:
            assert_review_chat_allowed(project_id, wf)
        except ReviewAccessError as exc:
            raise HTTPException(exc.status, exc.detail) from exc
        return wf

    @app.get("/api/projects/{project_id}/review/session")
    async def api_review_session(project_id: str) -> dict[str, Any]:
        from xagent.m5_reflection.review_chat import ensure_review_session, load_review_session

        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        wf = _guard_review_access(project_id)
        session = load_review_session(project_id)
        if not session:
            if wf == ProjectState.TASK_REVIEW:
                session = ensure_review_session(project_id)
            elif wf in (ProjectState.SEARCHING, ProjectState.OPTIMIZING):
                session = ensure_review_session(project_id, refresh_challenge=False)
            else:
                raise HTTPException(400, "尚无审查会话；请先完成至少一轮内层搜索")
        return {"project_id": project_id, "session": session}

    @app.post("/api/projects/{project_id}/review/chat")
    async def api_review_chat(
        project_id: str,
        body: ReviewChatBody,
        async_mode: bool = Query(False, alias="async"),
    ) -> dict[str, Any]:
        from xagent.m5_reflection.review_chat import review_chat_turn

        _guard_review_access(project_id)
        if not (body.message or "").strip():
            raise HTTPException(400, "message is required")
        msg = body.message.strip()

        def _run_chat() -> dict[str, Any]:
            return review_chat_turn(project_id, msg)

        if async_mode:
            from xagent.web.llm_jobs import submit_llm_job

            job_id = submit_llm_job(project_id, "review_chat", _run_chat)
            return {"project_id": project_id, "job_id": job_id, "status": "running", "async": True}
        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(None, _run_chat)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        append_session_log(project_id, "审查对话：用户发送消息")
        return {"project_id": project_id, **result}

    @app.post("/api/projects/{project_id}/review/apply-draft")
    async def api_review_apply_draft(project_id: str) -> dict[str, Any]:
        from xagent.m5_reflection.review_chat import apply_review_draft

        _guard_review_access(project_id)
        applied = apply_review_draft(project_id)
        append_session_log(project_id, "审查：已应用修改草案")
        record_action(project_id, "review_apply_draft", detail=str(applied))
        record_action_event(
            project_id,
            "review_apply_draft",
            status="succeeded",
            section="review",
            message="Review 修改草案已应用",
            detail={"applied": applied},
        )
        return {
            "project_id": project_id,
            "applied": applied,
            "action_result": build_action_result(
                project_id,
                "review_apply_draft",
                status="succeeded",
                visible_message="修改草案已应用，Manifest 与 Task Spec 已同步",
                section_progress={"id": "review", "status": "done"},
            ),
        }

    @app.post("/api/projects/{project_id}/review/continue-search")
    async def api_continue_search(project_id: str, body: ContinueSearchBody | None = None) -> dict[str, Any]:
        from xagent.m5_reflection.review_chat import apply_review_draft, load_review_session
        from xagent.web.job_service import get_active_job_for_project, start_agent_loop_run
        from xagent.web.round_review import get_round_review, is_waiting_round_review, signal_round_review_continue

        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        wf = get_project_state(project_id)
        if wf not in (ProjectState.SEARCHING, ProjectState.OPTIMIZING):
            raise HTTPException(400, "当前不在内层搜索阶段")
        apply = body.apply_draft if body else True
        applied = None
        if apply:
            session = load_review_session(project_id)
            draft = (session or {}).get("draft") or {}
            if draft.get("task_spec_delta") or draft.get("search_guidance"):
                applied = apply_review_draft(project_id)
        started_job_id: str | None = None
        if is_waiting_round_review(project_id):
            signal_round_review_continue(project_id)
            from xagent.web.round_review import clear_round_review_checkpoint

            clear_round_review_checkpoint(project_id)
            clear_pending_task(project_id)
            message = "Round Review 已确认，后台多轮搜索将继续"
        else:
            active = get_active_job_for_project(project_id)
            if active:
                raise HTTPException(
                    409,
                    f"已有进行中的搜索任务（{str(active.get('status'))}），请等待结束或点击「停止任务」后再继续",
                )
            from xagent.m5_reflection.review_chat import load_review_search_guidance

            guidance = load_review_search_guidance(project_id) or {}
            max_rounds = max(1, min(20, int(guidance.get("count") or 1)))
            started_job_id = start_agent_loop_run(project_id, max_rounds=max_rounds)
            message = f"已应用草案并启动{'单轮' if max_rounds == 1 else f'自动'}搜索（{max_rounds} 轮）"
        record_action(project_id, "continue_search_after_review", detail=str(applied or {}))
        record_action_event(
            project_id,
            "continue_search_after_review",
            status="succeeded",
            section="review",
            message=message,
            detail={"applied": applied or {}, "job_id": started_job_id},
        )
        return {
            "project_id": project_id,
            "state": wf.value,
            "applied_draft": applied,
            "job_id": started_job_id,
            "round_review": get_round_review(project_id),
            "action_result": build_action_result(
                project_id,
                "continue_search_after_review",
                status="succeeded",
                visible_message=message,
                section_progress={"id": "review", "status": "done"},
            ),
        }

    @app.post("/api/projects/{project_id}/review/confirm")
    async def api_confirm_review(project_id: str, body: ConfirmReviewBody | None = None) -> dict[str, Any]:
        from xagent.m5_reflection.review_chat import apply_review_draft, load_review_session
        from xagent.web.round_review import clear_round_review_checkpoint, get_round_review, is_waiting_round_review

        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        wf = get_project_state(project_id)
        if wf not in (ProjectState.SEARCHING, ProjectState.OPTIMIZING):
            raise HTTPException(400, "当前仅支持在内层搜索阶段确认轮次审查")
        apply = body.apply_draft if body else True
        applied = None
        if apply:
            session = load_review_session(project_id)
            draft = (session or {}).get("draft") or {}
            if draft.get("task_spec_delta") or draft.get("search_guidance"):
                applied = apply_review_draft(project_id)
        waiting_before = is_waiting_round_review(project_id)
        if waiting_before:
            clear_round_review_checkpoint(project_id)
            clear_pending_task(project_id)
        message = "审查已确认，可在 Overview 运行下一轮搜索"
        record_action(project_id, "confirm_round_review", detail=str(applied or {}))
        record_action_event(
            project_id,
            "confirm_round_review",
            status="succeeded",
            section="review",
            message=message,
            detail={"applied": applied or {}, "had_round_checkpoint": waiting_before},
        )
        return {
            "project_id": project_id,
            "state": wf.value,
            "applied_draft": applied,
            "round_review": get_round_review(project_id),
            "action_result": build_action_result(
                project_id,
                "confirm_round_review",
                status="succeeded",
                visible_message=message,
                section_progress={"id": "review", "status": "done"},
            ),
        }

    @app.post("/api/projects/{project_id}/ack-review")
    async def api_ack_review(project_id: str, body: AckReviewBody | None = None) -> dict[str, Any]:
        from xagent.m5_reflection.review_chat import apply_review_draft, load_review_session

        if get_project_state(project_id) != ProjectState.TASK_REVIEW:
            raise HTTPException(
                400,
                "「确认审查」仅用于基线后的任务审查阶段（task_review）。"
                "内层搜索每轮结束后请使用「应用草案并继续搜索」。",
            )
        apply = body.apply_draft if body else True
        applied = None
        if apply:
            session = load_review_session(project_id)
            draft = (session or {}).get("draft") or {}
            if draft.get("task_spec_delta") or draft.get("search_guidance"):
                applied = apply_review_draft(project_id)
        clear_pending_task(project_id)
        before = get_project_state(project_id)
        after = advance_workflow(project_id, user_ack_task_review=True)
        clear_pending_task(project_id)
        append_session_log(project_id, f"审查确认：{before.value} → {after.value}")
        record_action(project_id, "ack_review", detail=after.value)
        record_action_event(
            project_id,
            "ack_review",
            status="succeeded",
            section="review",
            message=f"审查确认：{before.value} → {after.value}",
            detail={"applied": applied or {}},
        )
        return {
            "project_id": project_id,
            "state": after.value,
            "previous": before.value,
            "applied_draft": applied,
            "action_result": build_action_result(
                project_id,
                "ack_review",
                status="succeeded",
                visible_message="审查已确认，请到 Overview 手动运行搜索",
                section_progress={"id": "review", "status": "done"},
            ),
        }

    # AI Generated Start — UI redesign APIs (P1/P2)
    @app.get("/api/projects/{project_id}/search-summary")
    async def api_search_summary(project_id: str) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        from xagent.m5_reflection.search_summary import load_search_summary

        doc = load_search_summary(project_id)
        return {
            "project_id": project_id,
            "summary": doc,
            "generated": doc is not None,
        }

    @app.post("/api/projects/{project_id}/search-summary/generate")
    async def api_generate_search_summary(project_id: str, force: bool = True) -> dict[str, Any]:
        if not project_dir(project_id).exists():
            raise HTTPException(404, "project not found")
        from xagent.m5_reflection.search_summary import generate_search_summary

        try:
            doc = generate_search_summary(project_id, force=force)
        except Exception as exc:
            raise HTTPException(500, f"生成搜索总结失败: {exc}") from exc
        return {"project_id": project_id, "summary": doc, "generated": True}

    @app.get("/api/model-zoo/templates")
    async def api_model_zoo_catalog(
        task_type: str | None = None,
        paradigm: str | None = None,
    ) -> dict[str, Any]:
        from xagent.models.registry import (
            list_blocks,
            list_mutators,
            list_templates,
            zoo_config,
            zoo_enabled,
        )

        templates = list_templates(task_type=task_type, paradigm=paradigm)
        return {
            "enabled": zoo_enabled(),
            "config": zoo_config(),
            "templates": [asdict(t) for t in templates],
            "blocks": [asdict(b) for b in list_blocks()],
            "mutators": [asdict(m) for m in list_mutators()],
        }

    @app.get("/api/model-zoo/catalog")
    async def api_model_zoo_catalog_v2(
        paradigm: str | None = None,
        exclude_aliases: bool = False,
    ) -> dict[str, Any]:
        from xagent.models.catalog.loader import catalog_entry, list_catalog_templates

        ids = list_catalog_templates()
        entries = []
        for tid in ids:
            try:
                card = catalog_entry(tid)
                if paradigm and paradigm not in (card.get("paradigms") or []):
                    continue
                if exclude_aliases and card.get("alias_of"):
                    continue
                entries.append(card)
            except Exception:
                continue
        return {"catalog_v2": True, "templates": entries}

    @app.get("/api/model-zoo/catalog/{template_id}")
    async def api_model_zoo_catalog_detail(template_id: str) -> dict[str, Any]:
        from xagent.models.catalog.loader import catalog_entry

        return catalog_entry(template_id)

    @app.get("/api/model-zoo/catalog/{template_id}/preview")
    async def api_model_zoo_catalog_preview(template_id: str) -> dict[str, Any]:
        import tempfile

        from xagent.models.catalog.loader import build_model_config_for_template
        from xagent.models.materialize import materialize_bundle

        mc = build_model_config_for_template(template_id, name="preview", input_dim=8, out_dim=1)
        with tempfile.TemporaryDirectory() as tmp:
            materialize_bundle(mc, {"task_type": "binary_classification"}, tmp)
            root = Path(tmp)
            files = sorted(p.name for p in root.iterdir() if p.is_file())
            return {"template_id": template_id, "files": files, "model_config": mc.to_dict()}

    @app.get("/api/config/public")
    async def api_config_public() -> dict[str, Any]:
        from xagent.shared.config import load_config

        cfg = load_config()
        safe: dict[str, Any] = {}
        secret_keys = {"api_key", "secret", "password", "token"}
        for key, val in cfg.items():
            if any(s in key.lower() for s in secret_keys):
                safe[key] = "***"
            elif key == "llm" and isinstance(val, dict):
                llm = dict(val)
                for lk in list(llm.keys()):
                    if any(s in lk.lower() for s in secret_keys):
                        llm[lk] = "***"
                safe[key] = llm
            else:
                safe[key] = val
        return {"config": safe}

    @app.get("/api/projects/{project_id}/experiments/{eid}/code-diff")
    async def api_experiment_code_diff(
        project_id: str,
        eid: str,
        compare_to: str | None = None,
    ) -> dict[str, Any]:
        from xagent.web.training_code import get_experiment_code_diff

        try:
            return get_experiment_code_diff(project_id, eid, compare_to=compare_to)
        except LookupError:
            raise HTTPException(404, "experiment not found") from None

    @app.websocket("/ws/projects/{project_id}/runs/{run_id}/logs")
    async def ws_run_logs(websocket: WebSocket, project_id: str, run_id: str) -> None:
        from xagent.m8_sandbox.stream_runner import read_run_progress
        from xagent.shared.stores.experiment_store import TERMINAL
        from xagent.shared.paths import artifact_dir

        await websocket.accept()
        offset = 0
        try:
            while True:
                log_path = artifact_dir(project_id, run_id) / "logs.txt"
                text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
                end = len(text)
                chunk = text[offset:] if offset < end else ""
                offset = end
                df = ExperimentStore().get_experiments(project_id)
                done = True
                progress = None
                if not df.empty:
                    row = df[df["experiment_id"] == run_id]
                    if not row.empty:
                        st = str(row.iloc[0].get("status", ""))
                        done = st in TERMINAL
                        progress = read_run_progress(project_id, run_id)
                await websocket.send_json(
                    {
                        "log": chunk,
                        "offset": offset,
                        "done": done,
                        "progress": progress,
                    }
                )
                if done:
                    break
                await asyncio.sleep(1.2)
        except WebSocketDisconnect:
            return

    # AI Generated End

    # AI Generated Start — SPA deep links (hash 路由仍为主；浏览器路径回退 index)
    install_spa_routes(app, _STATIC_DIR)
    # AI Generated End

    return app
# AI Generated End
