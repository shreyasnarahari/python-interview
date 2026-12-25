"""Reference for observability/build.

The bound fields are in one ContextVar, as a mapping that is replaced and never changed. A task
gets a copy of the context when it is created, so it sees what was bound then, and its own changes
stay with it. Changing a shared dictionary in place would break exactly that.

The formatter reads the context when it formats. That is right only if formatting happens in the
thread and task that made the log call. With a QueueHandler, that is no longer true; the diagnose
exercise is about it.
"""

import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sized
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from types import MappingProxyType

_BOUND: ContextVar[Mapping[str, object]] = ContextVar("bound", default=MappingProxyType({}))
_SENSITIVE = ("password", "secret", "token", "cookie", "authorization", "api_key")
_REDACTED = "[redacted]"
_LONGEST = 200


@contextmanager
def bind(**fields: object) -> Iterator[None]:
    token = _BOUND.set({**_BOUND.get(), **fields})
    try:
        yield
    finally:
        _BOUND.reset(token)


def log_event(logger: logging.Logger, level: int, event: str, **fields: object) -> None:
    # The percent sign has no meaning in an event, so it is passed as an argument.
    logger.log(level, "%s", event, extra={"event_fields": fields})


def _describe(value: object) -> object:
    if value is None or isinstance(value, str | int | float):
        return value
    name = type(value).__name__
    try:
        return f"<{name} of {len(value)}>" if isinstance(value, Sized) else f"<{name}>"
    except Exception:
        return f"<{name}>"


def _text(make: Callable[[], str]) -> str:
    try:
        return make()
    except Exception as error:
        return f"<{type(error).__name__} while formatting>"


class JsonFormatter(logging.Formatter):
    """Write each record as one line of JSON."""

    def format(self, record: logging.LogRecord) -> str:
        fields = {**_BOUND.get(), **getattr(record, "event_fields", {})}
        secrets = [
            _text(lambda value=value: str(value))  # type: ignore[misc]
            for name, value in fields.items()
            if _is_sensitive(name)
        ]
        # The longest first, in case one secret is a part of another.
        secrets = sorted(filter(None, secrets), key=len, reverse=True)

        def clean(value: object) -> object:
            value = _describe(value)
            if not isinstance(value, str):
                return _REDACTED if str(value) in secrets else value
            for secret in secrets:
                value = value.replace(secret, _REDACTED)
            return value if len(value) <= _LONGEST else value[:_LONGEST] + "..."

        line: dict[str, object] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": clean(_text(record.getMessage)),
        }
        for name, value in fields.items():
            line[name] = _REDACTED if _is_sensitive(name) else clean(value)
        if record.exc_info and (error := record.exc_info[1]) is not None:
            line["error_type"] = type(error).__name__
            line["error"] = clean(_text(lambda: str(error)))
        return json.dumps(line, ensure_ascii=False)


def _is_sensitive(name: str) -> bool:
    normalized = name.lower().replace("-", "_")
    return any(word in normalized for word in _SENSITIVE)


async def run_pipeline[T](
    name: str,
    records: Iterable[tuple[str, T]],
    handle: Callable[[T], Awaitable[None]],
    *,
    logger: logging.Logger,
) -> int:
    start = time.perf_counter()

    async def handle_one(record_id: str, data: T) -> bool:
        with bind(record_id=record_id):
            try:
                await handle(data)
            except Exception:
                logger.error("record failed", exc_info=True)
                return False
        return True

    with bind(pipeline=name):
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(handle_one(key, data)) for key, data in records]
        failed = sum(not task.result() for task in tasks)
        duration = round((time.perf_counter() - start) * 1000, 3)
        log_event(
            logger,
            logging.INFO,
            "pipeline finished",
            total=len(tasks),
            failed=failed,
            duration_ms=duration,
        )
    return failed
