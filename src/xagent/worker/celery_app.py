# AI Generated Start
"""Celery app factory for production-grade X-Agent workers."""

from __future__ import annotations

from typing import Any

from xagent.shared.config import load_config


def queue_config() -> dict[str, Any]:
    cfg = load_config()
    queue = cfg.get("queue") or {}
    return {
        "backend": queue.get("backend", "inprocess"),
        "broker_url": queue.get("broker_url", "redis://localhost:6379/0"),
        "result_backend": queue.get("result_backend", "redis://localhost:6379/1"),
        "task_soft_time_limit_sec": int(queue.get("task_soft_time_limit_sec", 7200)),
        "task_time_limit_sec": int(queue.get("task_time_limit_sec", 7500)),
        "fallback_inprocess": bool(queue.get("fallback_inprocess", False)),
    }


def create_celery_app():
    try:
        from celery import Celery
    except ImportError as exc:  # pragma: no cover - exercised through job_service fallback
        raise RuntimeError("Celery is not installed. Install project dependencies first.") from exc

    q = queue_config()
    app = Celery(
        "xagent",
        broker=q["broker_url"],
        backend=q["result_backend"],
        include=["xagent.worker.tasks"],
    )
    app.conf.update(
        task_track_started=True,
        task_soft_time_limit=q["task_soft_time_limit_sec"],
        task_time_limit=q["task_time_limit_sec"],
        worker_prefetch_multiplier=1,
        task_acks_late=True,
        result_extended=True,
    )
    return app


celery_app = create_celery_app()


# AI Generated End
