# AI Generated Start
# Celery + Redis Worker

X-Agent uses Celery + Redis for production-grade background Agent Loop execution.
The FastAPI web process submits jobs; Celery workers execute them and persist job
records under `data_lake/projects/<project_id>/agent_jobs/`.

## Start Redis

```bash
redis-server
```

Default configuration:

```yaml
queue:
  backend: celery
  broker_url: redis://localhost:6379/0
  result_backend: redis://localhost:6379/1
  fallback_inprocess: true
```

## Start Web

```bash
python -m xagent
```

## Start Worker

```bash
celery -A xagent.worker.celery_app:celery_app worker --loglevel=info
```

`python -m xagent.worker` prints the same recommended command.

## Development Fallback

When `queue.backend: celery` but Redis/Celery is unavailable, `fallback_inprocess:
true` lets `JobService` fall back to the legacy in-process runner. Production
deployments should set `fallback_inprocess: false` so queue failures are surfaced
clearly.

If **no worker process** is running (`celery … worker`), tasks stay in Celery
`PENDING` until:

1. **Submit time** (preferred): Web detects no worker via `inspect.ping()` and
   starts in-process immediately when `fallback_inprocess: true`.
2. **~90s after submit**: each UI snapshot poll runs `maybe_rescue_stale_celery_job`
   and switches to in-process.
3. **~15 min**: still `PENDING` → job marked `lost` (no auto restart unless rescue ran).

For local dev without a separate worker, set `queue.backend: inprocess` in config.

**“Waiting for Celery Worker” is not a deadlock** — the Web server is not blocked;
either no worker is consuming Redis, or the single worker is busy on a long
training run (default concurrency 1).

## Status Semantics

- `queued`: job record created and Celery task submitted.
- `running`: worker accepted the task.
- `retrying`: Celery retry state.
- `completed`: Agent Loop finished.
- `failed`: worker raised an error.
- `cancelled`: revoke/cancel requested or worker cooperatively stopped.
- `lost`: persisted job was active but Celery result state is unavailable.

The UI snapshot includes `active_job`, mission events, and attention queue items
so the user can see whether work is queued, running, cancelled, failed, or lost.
# AI Generated End
