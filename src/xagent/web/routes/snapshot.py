# AI Generated Start
"""Mission snapshot, SSE revision stream, and event read routes."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

from xagent.shared.paths import project_dir
from xagent.web.event_store import list_events
from xagent.web.ui_snapshot import build_ui_snapshot, current_snapshot_revision

router = APIRouter(prefix="/api/projects", tags=["mission-snapshot"])


def _build_snapshot_sync(
    project_id: str,
    *,
    sections: str | None,
    mode: str,
) -> dict[str, Any]:
    return build_ui_snapshot(project_id, sections=sections, mode=mode, use_cache=True)


@router.get("/{project_id}/ui-snapshot", response_model=None)
async def api_ui_snapshot(
    project_id: str,
    sections: str | None = Query(None, description="Comma-separated section filter (future use)"),
    mode: str = Query("full", description="full | poll (lite payload for polling)"),
    revision: int | None = Query(None, description="Client revision; returns 304 when unchanged (poll mode)"),
):
    if not project_dir(project_id).exists():
        raise HTTPException(404, "project not found")
    loop = asyncio.get_running_loop()
    try:
        body = await loop.run_in_executor(
            None,
            lambda: _build_snapshot_sync(project_id, sections=sections, mode=mode),
        )
    except FileNotFoundError:
        raise HTTPException(404, "project not found") from None
    if (
        revision is not None
        and str(mode).lower() in ("poll", "lite", "core")
        and int(body.get("revision") or 0) == int(revision)
    ):
        return JSONResponse(status_code=304, content={"project_id": project_id, "revision": revision})
    return body


@router.get("/{project_id}/snapshot/core", response_model=None)
async def api_snapshot_core(project_id: str, revision: int | None = None):
    return await api_ui_snapshot(project_id, mode="poll", revision=revision)


@router.get("/{project_id}/ui-events")
async def api_ui_events_sse(project_id: str, request: Request) -> StreamingResponse:
    if not project_dir(project_id).exists():
        raise HTTPException(404, "project not found")

    async def event_stream():
        last_rev: int | None = None
        while True:
            if await request.is_disconnected():
                break
            rev = await asyncio.get_running_loop().run_in_executor(
                None,
                lambda: current_snapshot_revision(project_id),
            )
            if last_rev is None or rev != last_rev:
                payload = json.dumps({"project_id": project_id, "revision": rev}, ensure_ascii=False)
                yield f"data: {payload}\n\n"
                last_rev = rev
            await asyncio.sleep(2.0)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )


@router.get("/{project_id}/events")
async def api_project_events(project_id: str, tail: int = 80) -> dict:
    if not project_dir(project_id).exists():
        raise HTTPException(404, "project not found")
    return {"project_id": project_id, "events": list_events(project_id, tail=tail)}


def install_snapshot_routes(app) -> None:
    app.include_router(router)


# AI Generated End
