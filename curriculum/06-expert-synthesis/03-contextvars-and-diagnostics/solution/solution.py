import asyncio
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar

_REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)
_REDACTED = "[redacted]"
_SENSITIVE_MARKERS = ("authorization", "cookie", "password", "secret", "token", "api_key")


@contextmanager
def request_context(request_id: str) -> Iterator[str]:
    if not isinstance(request_id, str):
        raise TypeError("request_id must be a string")
    if not request_id.strip():
        raise ValueError("request_id must not be blank")
    token = _REQUEST_ID.set(request_id)
    try:
        yield request_id
    finally:
        _REQUEST_ID.reset(token)


def current_request_id() -> str | None:
    return _REQUEST_ID.get()


async def request_id_after_await() -> str | None:
    await asyncio.sleep(0)
    return current_request_id()


def _is_sensitive(key: str) -> bool:
    normalized = key.lower().replace("-", "_")
    return any(marker in normalized for marker in _SENSITIVE_MARKERS)


def diagnostics(
    message: str,
    *,
    fields: Mapping[str, object] | None = None,
    error: BaseException | None = None,
) -> dict[str, str]:
    provided = {} if fields is None else fields
    secrets: list[str] = []
    for key, value in provided.items():
        secret = str(value)
        if _is_sensitive(key) and secret:
            secrets.append(secret)
    secrets.sort(key=len, reverse=True)

    def redact(value: object) -> str:
        text = str(value)
        for secret in secrets:
            text = text.replace(secret, _REDACTED)
        return text

    result = {
        "request_id": current_request_id() or "unbound",
        "message": redact(message),
    }
    for key, value in provided.items():
        result[f"field.{key}"] = _REDACTED if _is_sensitive(key) else redact(value)
    if error is not None:
        result["error_type"] = type(error).__name__
        result["error"] = redact(error)
    return result
