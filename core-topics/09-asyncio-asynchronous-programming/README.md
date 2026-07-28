# Module 09: Asyncio & Asynchronous Programming

## Overview & Mental Model
`asyncio` enables **single-threaded cooperative multitasking** using an **Event Loop**. Rather than switching OS threads preemptively, tasks voluntarily yield execution control back to the event loop whenever they pause for I/O (`await`).

---

## 1. Event Loop Architecture

```
                       +----------------------+
                       |  Asyncio Event Loop  |
                       +----------------------+
                        /         |        \
                       /          |         \
                Task 1         Task 2        Task 3
              (Awaiting I/O)  (Ready)     (Awaiting I/O)
```

1. **Event Loop**: Listens for I/O events (sockets, timers) using system primitives (`epoll`, `kqueue`, `select`).
2. **Coroutines (`async def`)**: Special functions returning coroutine objects. Execution pauses at `await` expressions.
3. **Tasks (`asyncio.create_task`)**: Wraps a coroutine into a scheduled event loop execution unit.
4. **Futures (`asyncio.Future`)**: Low-level object representing an eventual result of an asynchronous computation.

---

## 2. Key Async Primitives

### `asyncio.gather(*aws)`
Runs multiple awaitable objects concurrently and returns a list of aggregated results in the order passed:

```python
import asyncio

async def fetch_api(url, delay):
    await asyncio.sleep(delay)
    return f"Data from {url}"

async def main():
    results = await asyncio.gather(
        fetch_api("api/v1", 1),
        fetch_api("api/v2", 2)
    )
    print(results)  # ['Data from api/v1', 'Data from api/v2']
```

### `asyncio.TaskGroup` (Python 3.11+)
Provides structured concurrency. If any task inside the group raises an exception, all other running tasks in the group are automatically cancelled:

```python
async def main():
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(fetch_api("api/v1", 1))
        t2 = tg.create_task(fetch_api("api/v2", 2))
    # Both tasks guaranteed to be complete here
```

---

## 3. Critical Async Pitfalls
1. **Calling Synchronous Blocking Functions**: Calling `time.sleep()`, `requests.get()`, or heavy CPU algorithms directly inside a coroutine freezes the single-threaded event loop.
   - *Fix*: Offload blocking functions to thread pools via `await loop.run_in_executor(None, sync_fn)`.
2. **Un-awaited Coroutines**: Calling an `async def` function without `await` or `asyncio.create_task()` creates a coroutine object but does not schedule it for execution, triggering a `RuntimeWarning: coroutine was never awaited`.
