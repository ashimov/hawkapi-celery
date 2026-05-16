# Changelog

## 0.1.0 — 2026-05-16

Initial release.

- `init_celery(app, ...)` + `app.state.celery`.
- `@task(celery_app, ...)` decorator with `async def` support (runs coroutines on a private event loop) and auto-retry knobs.
- Beat schedule helpers — `Periodic`, `add_periodic`, `every`, `every_seconds`, re-exported `crontab`.
- Healthchecks — `check_broker`, `check_workers`, `healthcheck` → `HealthReport`.
- Request-context propagation between HTTP handlers and workers (`bind_context`, `current_context`, `attach_context_signals`).
- DI helpers — `Depends(get_celery)`, `get_task_result(task_id, request)`.
- Test fixtures — `eager_mode`, `record_tasks` / `TaskRecorder`.
- Retry helper — `compute_backoff` with decorrelated jitter.
- Extras: `[redis]`.
