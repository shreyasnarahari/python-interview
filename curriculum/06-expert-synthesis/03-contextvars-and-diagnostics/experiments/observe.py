import asyncio
from contextvars import ContextVar

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


async def demonstrate() -> None:
    parent_token = request_id.set("parent")

    async def child(name: str) -> str | None:
        token = request_id.set(name)
        try:
            await asyncio.sleep(0)
            return request_id.get()
        finally:
            request_id.reset(token)

    try:
        assert await asyncio.gather(child("first"), child("second")) == [
            "first",
            "second",
        ]
        assert request_id.get() == "parent"
    finally:
        request_id.reset(parent_token)
    assert request_id.get() is None


def main() -> None:
    asyncio.run(demonstrate())
