"""Task decorators — sync, async-coroutine, and retry helpers."""

from __future__ import annotations

import asyncio
import functools
import inspect
import random
from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar

from celery import Celery

P = ParamSpec("P")
R = TypeVar("R")


def task(
    celery_app: Celery,
    *,
    name: str | None = None,
    queue: str | None = None,
    bind: bool = False,
    autoretry_for: tuple[type[BaseException], ...] = (),
    retry_backoff: bool | int | float = False,
    retry_backoff_max: int = 600,
    retry_jitter: bool = True,
    max_retries: int = 3,
    **task_kwargs: Any,
) -> Callable[[Callable[P, R]], Any]:
    """Register ``fn`` as a Celery task with sensible retry defaults.

    The wrapper auto-detects ``async def`` and runs the coroutine on a private
    event loop for each invocation. For sync functions it forwards as-is.
    """

    def decorator(fn: Callable[P, R]) -> Any:
        register_kwargs: dict[str, Any] = {
            "name": name or f"{fn.__module__}.{fn.__qualname__}",
            "queue": queue,
            "bind": bind,
            "autoretry_for": autoretry_for,
            "retry_backoff": retry_backoff,
            "retry_backoff_max": retry_backoff_max,
            "retry_jitter": retry_jitter,
            "max_retries": max_retries,
            **task_kwargs,
        }
        register_kwargs = {k: v for k, v in register_kwargs.items() if v is not None}

        if inspect.iscoroutinefunction(fn):

            @functools.wraps(fn)
            def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
                return _run_coroutine(fn, *args, **kwargs)  # type: ignore[arg-type]

            return celery_app.task(**register_kwargs)(wrapper)
        return celery_app.task(**register_kwargs)(fn)

    return decorator


def _run_coroutine(coro_fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Run ``coro_fn(*args, **kwargs)`` on a private event loop."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Nested call — bail rather than block the outer loop.
            raise RuntimeError("cannot run coroutine task inside an active event loop")
    except RuntimeError:
        loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro_fn(*args, **kwargs))
    finally:
        loop.close()
        asyncio.set_event_loop(None)


def compute_backoff(
    attempt: int, *, base: float = 1.0, cap: float = 60.0, jitter: bool = True
) -> float:
    """Compute exponential backoff with optional decorrelated jitter.

    Useful when scheduling manual retries via ``task.retry(countdown=...)``.
    """
    delay = min(cap, base * (2 ** max(0, attempt - 1)))
    if jitter:
        delay = random.uniform(base, max(base, delay))  # noqa: S311 - not crypto
    return delay


__all__ = ["compute_backoff", "task"]
