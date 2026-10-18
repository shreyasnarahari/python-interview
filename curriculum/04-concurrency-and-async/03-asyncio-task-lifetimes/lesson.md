# Asyncio task lifetimes

**Category: Python standard library, Python 3.11+ structured concurrency.** `async def` defines a coroutine function. Calling it creates a coroutine object; scheduling creates a task driven by an event loop.

```python verified
import asyncio

async def value(number: int) -> int:
    await asyncio.sleep(0)
    return number

async def collect() -> list[int]:
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(value(number)) for number in range(3)]
    return [task.result() for task in tasks]

assert asyncio.run(collect()) == [0, 1, 2]
```

`TaskGroup` waits for all children. If a child fails, it cancels the other children and raises an `ExceptionGroup` after cleanup. Cancellation is a request delivered at an await point; CPU-bound Python code must provide its own cancellation boundaries.

Use `asyncio.gather` when its independent-task semantics are intended, not as an automatic replacement for structured lifetime ownership. Store strong references to background tasks and define who awaits or cancels them.
