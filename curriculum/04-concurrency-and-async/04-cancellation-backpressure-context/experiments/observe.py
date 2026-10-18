import asyncio
from contextvars import ContextVar

request_id = ContextVar("request_id", default="missing")


async def demonstrate() -> None:
    request_id.set("parent")
    child_value = None

    async def child() -> None:
        nonlocal child_value
        child_value = request_id.get()
        request_id.set("child")

    await asyncio.create_task(child())
    assert child_value == "parent"
    assert request_id.get() == "parent"


def main() -> None:
    asyncio.run(demonstrate())
