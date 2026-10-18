import asyncio
from collections.abc import AsyncIterable
from typing import cast

_END = object()


async def bounded_collect(source: AsyncIterable[int], capacity: int) -> list[int]:
    if capacity < 1:
        raise ValueError("capacity must be positive")
    queue: asyncio.Queue[object] = asyncio.Queue(maxsize=capacity)

    async def produce() -> None:
        try:
            async for item in source:
                await queue.put(item)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            await queue.put(error)
        else:
            await queue.put(_END)

    producer = asyncio.create_task(produce())
    results: list[int] = []
    try:
        while True:
            message = await queue.get()
            if message is _END:
                return results
            if isinstance(message, Exception):
                raise message
            results.append(cast(int, message))
    finally:
        if not producer.done():
            producer.cancel()
        await asyncio.gather(producer, return_exceptions=True)
