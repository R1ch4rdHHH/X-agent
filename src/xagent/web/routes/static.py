# AI Generated Start
"""SPA route registration."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse


def install_spa_routes(app: FastAPI, static_dir: Path) -> None:
    # AI Generated Start
    react_dir = static_dir / "react"

    def _index_path() -> Path:
        react_index = react_dir / "index.html"
        if react_index.exists():
            return react_index
        return static_dir / "index.html"

    def _spa_index() -> FileResponse:
        index = _index_path()
        if not index.exists():
            raise HTTPException(404, "SPA not built")
        return FileResponse(index)
    # AI Generated End

    for path in (
        "/launch",
        # AI Generated Start
        "/mission-control",
        # AI Generated End
        "/command-center",
        "/dashboard",
        "/projects",
        "/projects/new",
        "/runs",
        "/data",
        "/settings",
        "/model-zoo",
        "/workspace",
        "/history",
        "/runs/{session_id}",
    ):
        app.add_api_route(path, _spa_index, methods=["GET"], include_in_schema=False)


# AI Generated End
