from collections.abc import Awaitable, Iterable


async def run_all[T](operations: Iterable[Awaitable[T]]) -> list[T]:
    """Run all awaitables in a TaskGroup and return results in input order."""
    raise NotImplementedError
