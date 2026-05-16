"""Task decorator — sync, async, retry helpers."""

from __future__ import annotations

from celery import Celery

from hawkapi_celery import compute_backoff, eager_mode, task


def test_sync_task_runs_inline(celery_app: Celery) -> None:
    @task(celery_app, name="t.add")
    def add(a: int, b: int) -> int:
        return a + b

    with eager_mode(celery_app):
        result = add.delay(2, 3).get()
    assert result == 5


def test_async_task_runs_via_event_loop(celery_app: Celery) -> None:
    @task(celery_app, name="t.aadd")
    async def aadd(a: int, b: int) -> int:
        return a + b

    with eager_mode(celery_app):
        result = aadd.delay(10, 20).get()
    assert result == 30


def test_task_registers_under_explicit_name(celery_app: Celery) -> None:
    @task(celery_app, name="custom.name")
    def fn() -> str:
        return "ok"

    assert fn.name == "custom.name"
    assert "custom.name" in celery_app.tasks


def test_compute_backoff_increases() -> None:
    a1 = compute_backoff(1, base=1, cap=60, jitter=False)
    a2 = compute_backoff(3, base=1, cap=60, jitter=False)
    assert a2 > a1


def test_compute_backoff_capped() -> None:
    assert compute_backoff(20, base=1, cap=10, jitter=False) == 10
