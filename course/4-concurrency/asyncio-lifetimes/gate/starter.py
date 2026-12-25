"""Gate: a hedged request. brief.md states what must hold."""

from collections.abc import Awaitable, Callable


async def hedged[T](
    primary: Callable[[], Awaitable[T]],
    backup: Callable[[], Awaitable[T]],
    *,
    delay: float,
) -> T:
    raise NotImplementedError
