# Topic 09 — Hard Questions

### Q1: What is Structured Concurrency, and how does `asyncio.TaskGroup` implement it in Python 3.11+?
**Answer**:
Structured Concurrency ensures that asynchronous tasks created within a block are tied to the block's lifetime hierarchy.
`asyncio.TaskGroup` implements structured concurrency using an async context manager (`async with asyncio.TaskGroup() as tg:`).
If any child task inside the group raises an unhandled exception, `TaskGroup` immediately cancels all remaining sibling tasks in the group and raises an `ExceptionGroup` upon exit.
