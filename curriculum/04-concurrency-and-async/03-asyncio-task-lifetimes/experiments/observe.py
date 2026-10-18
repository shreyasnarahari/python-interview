import asyncio


async def demonstrate() -> None:
    cancelled = asyncio.Event()

    async def slow() -> None:
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            cancelled.set()
            raise

    async def fail() -> None:
        await asyncio.sleep(0)
        raise ValueError("injected")

    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(slow())
            group.create_task(fail())
    except ExceptionGroup as error:
        assert any(isinstance(item, ValueError) for item in error.exceptions)
    assert cancelled.is_set()


def main() -> None:
    asyncio.run(demonstrate())
