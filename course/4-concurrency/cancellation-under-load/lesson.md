# Cancellation under load

After this unit you can keep a pipeline correct when it is full, when a part of it fails, and when somebody cancels it at the worst possible moment. You can also test all of those moments instead of hoping.

You need [asyncio-lifetimes](../asyncio-lifetimes/) first. Statements describe the standard library (`asyncio`) unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

A pipeline has a source, some workers, and a place where work waits. Three rules keep it healthy.

**Every waiting place has a limit.** If the source is faster than the workers, something grows: a queue, a set of tasks, a dictionary of results. A limit turns "grows" into "the source has to wait". That is called *backpressure*. `asyncio.Queue(maxsize=n)` does it for a queue. Everything else that waits needs a limit of its own, and the easy one to forget is **the results that are done but not yet delivered**.

**Every message has a kind.** A consumer has to tell apart "here is an item", "there are no more items" and "the source failed". If the source can die without sending one of these, its consumer waits forever.

**Every wait can be cancelled.** `CancelledError` can appear at any `await`: while putting into a full queue, during a retry delay, in the middle of cleanup. Correct code does not avoid these moments. It has the right `finally` around each of them.

## Where the model stops

### Who was cancelled?

`CancelledError` has two meanings. *My caller wants me to stop*, or *something I was waiting for was cancelled*. They look the same, but the right reactions are opposite: pass the first one on, and treat the second one as a failure. A task counts the requests to cancel it, and `task.cancelling()` returns that number:

```python verified
import asyncio


async def who_cancelled(dependency: asyncio.Future[None]) -> str:
    task = asyncio.current_task()
    assert task is not None
    try:
        await dependency
    except asyncio.CancelledError:
        # Real code must raise again in the first case. This returns only to show the answer.
        return "my caller" if task.cancelling() else "my dependency"
    return "nobody"


async def main() -> None:
    loop = asyncio.get_running_loop()
    for cancel_the_task, expected in ((False, "my dependency"), (True, "my caller")):
        dependency = loop.create_future()
        task = asyncio.create_task(who_cancelled(dependency))
        await asyncio.sleep(0)
        (task if cancel_the_task else dependency).cancel()
        assert await task == expected


asyncio.run(main())
```

Why this matters: **a `TaskGroup` does not treat a cancelled child as a failure.** A worker that dies from a foreign `CancelledError` simply vanishes, and the group carries on. Connection pools and other libraries do cancel their own futures, so this happens in real programs.

There is another way to tell the two apart. `await task` mixes them up, but `asyncio.wait([task])` does not: it raises `CancelledError` only if *you* are cancelled. Afterwards you can ask the task itself with `task.cancelled()`.

### A cancellation can be used up

`asyncio.timeout()` is built on cancellation. When the time is over it cancels the current task, catches the `CancelledError` at the end of its block, calls `task.uncancel()` to take its own request back, and raises `TimeoutError` instead. This works only if the `CancelledError` gets through to it. Code inside the block that swallows it switches the timeout off:

```python verified
import asyncio


async def stubborn() -> str:
    try:
        await asyncio.sleep(60)
    except asyncio.CancelledError:
        pass  # wrong: this was not ours to swallow
    return "finished anyway"


async def main() -> None:
    async with asyncio.timeout(0.01) as limit:
        result = await stubborn()
        await asyncio.sleep(0.05)  # far beyond the limit, and nobody stops us
    assert result == "finished anyway"
    assert limit.expired()  # the time was over, but there was no TimeoutError


asyncio.run(main())
```

The task is cancelled only once. After that request has been swallowed, everything else in the block runs as long as it likes. In a retry loop that means one more attempt after another.

You rarely need `uncancel()` yourself. It is for code that builds its own `timeout()` or `TaskGroup`.

### Threads do not see your cancellation

`await asyncio.to_thread(function)` stops *waiting* when it is cancelled. The thread keeps running until the function returns. If the function holds a lock or a file, it still holds it.

## Worked examples

### Fails: the end marker that nobody takes

A producer tells its consumer that it is done, whatever happens. That sounds careful.

```python verified
import asyncio


async def produce(queue: asyncio.Queue[int | None]) -> None:
    try:
        for number in range(10):
            await queue.put(number)
    finally:
        await queue.put(None)  # "always tell the consumer"


async def main() -> str:
    queue: asyncio.Queue[int | None] = asyncio.Queue(maxsize=1)
    producer = asyncio.create_task(produce(queue))
    await queue.get()
    await asyncio.sleep(0)  # the queue is full again
    producer.cancel()  # the consumer has failed, so it stops the producer
    await asyncio.wait([producer], timeout=0.05)
    state = "ended" if producer.done() else "still waiting"
    producer.cancel()
    return state


assert asyncio.run(main()) == "still waiting"
```

The cancellation interrupted the first `put()`. Then `finally` started another one on the same full queue. Its only consumer is gone, so it waits forever, and so does everybody who waits for the producer.

End markers are for the *normal* end. After a failure, cancel the other side instead. A `TaskGroup` does that for you.

From 3.13, `queue.shutdown()` replaces the markers [claim:asyncio.queue.shutdown]. It never waits. Consumers take what is left and then get `QueueShutDown`. Before that, put one marker per consumer after a normal end, and rely on cancellation for everything else:

```python verified
import asyncio
import sys


async def total(numbers: list[int]) -> int:
    queue: asyncio.Queue[int | None] = asyncio.Queue(maxsize=1)
    result = 0

    async def produce() -> None:
        for number in numbers:
            await queue.put(number)
        if sys.version_info >= (3, 13):
            queue.shutdown()
        else:
            await queue.put(None)

    async def consume() -> None:
        nonlocal result
        while True:
            try:
                number = await queue.get()
            except Exception as error:
                assert type(error).__name__ == "QueueShutDown"
                return
            if number is None:
                return
            result += number

    async with asyncio.TaskGroup() as group:
        group.create_task(produce())
        group.create_task(consume())
    return result


assert asyncio.run(total([1, 2, 3])) == 6
```

### Closing what you opened

Leaving an `async for` early does not close an async generator (language). Its `finally` runs when somebody calls `aclose()`, or at some later time that you do not control. Whoever starts iterating is responsible, and `contextlib.aclosing` makes it one line:

```python verified
import asyncio
from collections.abc import AsyncIterator
from contextlib import aclosing

log: list[str] = []


async def rows() -> AsyncIterator[int]:
    try:
        yield 1
        yield 2
    finally:
        await asyncio.sleep(0)
        log.append("connection returned")


async def main() -> None:
    stream = rows()
    async for _ in stream:
        break
    log.append("after the plain loop")
    await stream.aclose()

    async with aclosing(rows()) as stream:
        async for _ in stream:
            break
    log.append("after aclosing")


asyncio.run(main())
assert log == [
    "after the plain loop",
    "connection returned",
    "connection returned",
    "after aclosing",
]
```

### Work that must not stop halfway

Sometimes a step has to finish even if you are cancelled: committing, or giving a lease back. `asyncio.shield(task)` lets the *wait* be cancelled while the task goes on. That creates a task without an owner, so `shield` alone is only half of the pattern. Keep the task, and wait for it before you leave:

```python verified
import asyncio

log: list[str] = []


async def commit() -> None:
    await asyncio.sleep(0.01)
    log.append("committed")


async def save() -> None:
    task = asyncio.create_task(commit())
    try:
        await asyncio.shield(task)
    except asyncio.CancelledError:
        await asyncio.wait([task])  # finish first
        log.append("then stop")
        raise


async def main() -> None:
    task = asyncio.create_task(save())
    await asyncio.sleep(0)
    task.cancel()
    await asyncio.wait([task])
    assert task.cancelled()


asyncio.run(main())
assert log == ["committed", "then stop"]
```

Give the shielded work a time limit. Otherwise your caller's cancellation can take forever.

### Testing every bad moment

You cannot guess the one `await` where cancelling goes wrong, but you can try them all. Run the operation, let the event loop make *n* turns, cancel, and check what must hold. Then do it again for the next *n*:

```python verified
import asyncio


class Pool:
    def __init__(self) -> None:
        self.free = 1

    async def use(self) -> None:
        self.free -= 1
        try:
            await asyncio.sleep(0)
            await asyncio.sleep(0)
        finally:
            self.free += 1


async def sweep() -> int:
    for turn in range(10):
        pool = Pool()
        task = asyncio.create_task(pool.use())
        for _ in range(turn):
            await asyncio.sleep(0)
        task.cancel()
        await asyncio.wait([task])
        assert pool.free == 1, f"lost a connection when cancelled at turn {turn}"
    return turn + 1


assert asyncio.run(sweep()) == 10
```

Combine the sweep with random load from a *seeded* generator, so that a failure can be repeated. After every run, count: each item that was read has exactly one fate.

### Context in other threads

A `ContextVar` holds a value such as a request ID for the current task. A new task gets a copy of the context, so what it sets does not leak back. `asyncio.to_thread()` passes the context on. `loop.run_in_executor()` does not:

```python verified
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar, copy_context

request_id: ContextVar[str] = ContextVar("request_id", default="none")


async def main() -> None:
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(1) as pool:
        await loop.run_in_executor(pool, request_id.get)  # starts the thread
        request_id.set("r-7")
        assert await asyncio.to_thread(request_id.get) == "r-7"
        assert await loop.run_in_executor(pool, request_id.get) == "none"
        assert await loop.run_in_executor(pool, copy_context().run, request_id.get) == "r-7"


asyncio.run(main())
```

The first line in the block matters. On free-threaded builds, a new thread starts with a copy of the context of whoever created it [claim:threads.context.inherited-by-new-thread]. A pool that is created inside a request then reports that request's ID forever. Pass the context explicitly, and the result is the same everywhere.

## Edge cases

- **Limits that are off by one.** A producer that has read an item and waits in `put()` holds one more item than the queue does. Say which number you promise.
- **Results in order.** If item 1 is slow, the results of 2, 3, 4 and so on pile up. A limit on the workers does not limit that pile. Count an item from the moment it is read until its result has been taken.
- **Failing in order.** Decide whether an error overtakes earlier results or waits for its turn, and write it down.
- **Retry delays** are ordinary waits. `asyncio.sleep` in a loop is fine as long as nothing around it catches `CancelledError`.
- **A timed-out request may have succeeded.** Repeating it is safe only if the receiver recognizes repeats, for example by a key that stays the same for every attempt.
- **`except Exception` does not catch `CancelledError`**, because it derives from `BaseException` (language). `except BaseException` and a bare `except` do. After either one, raise again.
- **Cleanup can be cancelled too.** An `await` in `finally` may be interrupted by a second cancellation. Do the part that must happen first, or put it into an inner `finally`.
- **`aclose()` can fail.** Then its error must reach the consumer like any other failure of the source.

## When not to use it

- **A short, finite list:** `TaskGroup` with one task per item is simpler, and the list is in memory anyway.
- **No order needed:** skip the reorder buffer and hand out results as they come.
- **One worker is enough:** a plain `async for` loop has perfect backpressure and nothing to cancel.
- **Work that must survive a crash:** no queue in memory helps. Use a broker or a database table, and make the receiver ignore repeats.

## Sources

- [Task cancellation](https://docs.python.org/3/library/asyncio-task.html#task-cancellation), with the notes on `cancelling()` and `uncancel()`
- [Timeouts](https://docs.python.org/3/library/asyncio-task.html#timeouts) and [shielding](https://docs.python.org/3/library/asyncio-task.html#shielding-from-cancellation)
- [Queues](https://docs.python.org/3/library/asyncio-queue.html)
- [contextvars and asyncio](https://docs.python.org/3/library/contextvars.html#asyncio-support)
