from collections.abc import AsyncIterable


async def bounded_collect(source: AsyncIterable[int], capacity: int) -> list[int]:
    """Collect integers through a bounded channel with end, error, and cancellation handling."""
    raise NotImplementedError
