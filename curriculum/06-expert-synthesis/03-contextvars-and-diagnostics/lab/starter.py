from collections.abc import Iterator, Mapping
from contextvars import ContextVar

_REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)


def request_context(request_id: str) -> Iterator[str]:
    """Bind a validated request ID and reset its token on every exit."""
    raise NotImplementedError


def current_request_id() -> str | None:
    return _REQUEST_ID.get()


async def request_id_after_await() -> str | None:
    """Return the active ID after a deterministic scheduling boundary."""
    raise NotImplementedError


def diagnostics(
    message: str,
    *,
    fields: Mapping[str, object] | None = None,
    error: BaseException | None = None,
) -> dict[str, str]:
    """Include the request ID and redact sensitive keys and their known values."""
    raise NotImplementedError
