# Asyncio lifetimes

After this unit you can say, for every task in a program, who owns it: who waits for it, who cancels it, and who hears about its failure. You can also prove that no task outlives its owner.

Statements describe the standard library (`asyncio`) unless they are marked otherwise. `[claim:…]` marks a statement that depends on the Python version. CI tests it on every version.

## The model

Three things are easy to mix up:

- **A coroutine object** is what `fetch()` returns when `fetch` is an `async def`. Nothing has run yet. (language)
- **A task** is a coroutine that the event loop runs. `asyncio.create_task()` makes one and returns at once.
- **Awaiting** means "pause me until this is done, then give me its result or its error".

`await fetch()` runs the coroutine as part of the current task, so there is only one thing going on. `create_task(fetch())` starts a second thing. From that moment somebody has to own it, and ownership means three duties:

1. **Wait** for the task to end.
2. **Cancel** it when its result is no longer needed.
3. **Look at** its error.

`asyncio.TaskGroup` takes over all three. The `async with` block does not end before every child has ended. If a child fails, the group cancels the others, waits for their cleanup, and raises the failures in an `ExceptionGroup`. This is called structured concurrency: tasks end where they began, like local variables.

```python verified
import asyncio


async def fail(error: Exception) -> None:
    raise error


async def main() -> list[str]:
    handled: list[str] = []
    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(fail(ValueError("bad input")))
            group.create_task(fail(OSError("disk full")))
    except* ValueError as caught:
        handled += [f"rejected: {error}" for error in caught.exceptions]
    except* OSError as caught:
        handled += [f"retry later: {error}" for error in caught.exceptions]
    return handled


assert asyncio.run(main()) == ["rejected: bad input", "retry later: disk full"]
```

Both children failed before the group could cancel either, so the group holds two errors. `except*` handles one type at a time and raises again whatever no clause matched. (language)

## Where the model stops

**Cancelling is a request, not an action.** `task.cancel()` only arranges that `CancelledError` is raised inside the task, at the `await` where it is paused, the next time the loop runs it. The task may then clean up, which can take many turns of the loop. It may even refuse. So "cancelled" and "ended" are different moments, and only awaiting the task tells you about the second one.

**A task that never awaits cannot be cancelled.** A loop that computes for ten seconds blocks everything, including the delivery of the cancellation.

**The event loop does not keep your task alive.** It holds only weak references to tasks [claim:asyncio.tasks.weakly-referenced]. A task that waits for something that only the task itself refers to can be garbage collected in the middle of its work. A `TaskGroup` holds strong references. If you call `create_task()` yourself, you have to.

**Not every tool owns what it runs.** These differences cause most lifetime bugs:

| Tool | One child fails | You are cancelled | Results |
|---|---|---|---|
| `TaskGroup` | cancels and awaits the others | cancels and awaits all | you read them from the tasks |
| `gather(*aws)` | raises at once; the others **keep running** | cancels and awaits all | list in input order |
| `gather(*aws, return_exceptions=True)` | waits for all; errors are results | cancels and awaits all | list in input order |
| `asyncio.wait(tasks)` | does not raise | leaves the tasks **running** | two *sets*, without an order |

`asyncio.wait()` is a tool to look at tasks, not to own them. It never cancels anything, and its timeout does not cancel either. Use it when you need to react to whichever task ends first, and keep the ownership in your own `try`/`finally`.

## Worked examples

### Fails: the cleanup runs too late

This function cancels its helper and returns. It looks tidy.

```python verified
import asyncio

events: list[str] = []


async def heartbeat() -> None:
    try:
        while True:
            events.append("beat")
            await asyncio.sleep(0.01)
    finally:
        await asyncio.sleep(0)  # for example: say goodbye to the server
        events.append("heartbeat closed")


async def export() -> None:
    task = asyncio.create_task(heartbeat())
    await asyncio.sleep(0)
    task.cancel()
    events.append("export returned")


async def main() -> None:
    await export()
    await asyncio.sleep(0.01)


asyncio.run(main())
assert events == ["beat", "export returned", "heartbeat closed"]
```

The last two events are in the wrong order. The caller believes that the export is over and may close the connection that the heartbeat still uses. The missing piece is an `await` after `cancel()`, and it belongs in `finally`, because `export()` can also fail or be cancelled:

```python verified
import asyncio

events: list[str] = []


async def heartbeat() -> None:
    try:
        await asyncio.sleep(60)
    finally:
        await asyncio.sleep(0)
        events.append("heartbeat closed")


async def export() -> None:
    task = asyncio.create_task(heartbeat())
    try:
        await asyncio.sleep(0)
        raise OSError("disk full")
    finally:
        task.cancel()
        await asyncio.wait([task])  # waits, and does not raise the task's own error
        events.append("export ended")


try:
    asyncio.run(export())
except OSError:
    events.append("caller sees the error")
assert events == ["heartbeat closed", "export ended", "caller sees the error"]
```

### A failure that nobody hears

A task keeps its error until somebody asks for it. If nobody ever does, `asyncio` writes "Task exception was never retrieved" to the log, but only when the task is garbage collected. That can be much later, or never while a reference exists.

```python verified
import asyncio
import gc


async def refresh() -> None:
    raise OSError("cache server is down")


async def main() -> list[str]:
    log: list[str] = []
    loop = asyncio.get_running_loop()
    loop.set_exception_handler(lambda _, context: log.append(context["message"]))
    task = asyncio.create_task(refresh())
    await asyncio.sleep(0.01)
    assert task.done() and log == []  # it failed, and we do not know it
    del task
    gc.collect()
    return log


assert asyncio.run(main()) == ["Task exception was never retrieved"]
```

`task.add_done_callback(function)` calls `function(task)` shortly after the task has ended, so you can look at the result right away. Two details matter there. `task.exception()` *raises* `CancelledError` if the task was cancelled, so ask `task.cancelled()` first. Calling `task.exception()` also marks the error as seen, so the log message does not appear.

### Finding what is stuck

Turn on debug mode while you develop: `asyncio.run(main(), debug=True)`, or `PYTHONASYNCIODEBUG=1`. It reports coroutines that were never awaited together with the place that created them, and every step that blocks the loop for more than `slow_callback_duration` seconds, which is 0.1 by default.

```python verified
import asyncio
import logging
import time

messages: list[str] = []


class Collect(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        messages.append(record.getMessage())


logging.getLogger("asyncio").addHandler(Collect())


async def blocks_the_loop() -> None:
    time.sleep(0.15)  # should be: await asyncio.sleep(0.15)


asyncio.run(blocks_the_loop(), debug=True)
assert any("blocks_the_loop" in text and "took 0.1" in text for text in messages)
```

For a program that already hangs, Python 3.14 and later can show its tasks from outside [claim:asyncio.tools.inspect-process]:

```bash
python -m asyncio ps PID       # a table of tasks and what each one awaits
python -m asyncio pstree PID   # the same as a tree
```

Use the same Python version as the target. Reading another process usually needs extra rights; on Linux that often means `sudo`. On older versions, print `asyncio.all_tasks()` and each `task.get_stack()` from inside the program instead.

## Edge cases

- **Children that fail together.** Do not assume that an `ExceptionGroup` holds exactly one error.
- **A child that is cancelled.** A `TaskGroup` does not treat it as a failure: the block continues, and `task.result()` raises `CancelledError` later. Asking a cancelled task for its result is a common way to turn somebody else's cancellation into your own.
- **Errors during cleanup.** A cancelled task can end with another error from its `finally` block. If you await it carelessly, that error replaces the result you already have.
- **An empty input.** `gather()` and `TaskGroup` accept it. `asyncio.wait([])` raises `ValueError`.
- **Starting a task in a group that has ended** raises `RuntimeError`. From 3.13 the group also closes the coroutine for you; on 3.12 it stays open and Python warns that it was never awaited [claim:asyncio.taskgroup.closes-late-coroutine].
- **Ending a group early.** 3.15 added `TaskGroup.cancel()` [claim:asyncio.taskgroup.cancel-method]. Before that, raise a private exception in the block and catch it outside with `except*`.
- **Never swallow `CancelledError`.** If you catch it to clean up, raise it again. Otherwise `asyncio.timeout()` and `TaskGroup` above you stop working, because both are built on it.

## When not to use it

- **One operation after another:** just `await`. A task that you await on the next line adds work and gives nothing.
- **An unknown number of items:** a group creates one task per item, so a million items means a million tasks. Use a fixed number of workers, as in [cancellation-under-load](../cancellation-under-load/).
- **When one failure must not stop the others:** `TaskGroup` is the wrong default. Use `gather(..., return_exceptions=True)` for a fixed set of tasks, or a supervisor for tasks that come and go.
- **CPU-bound work:** tasks take turns on one thread. Use [processes](../processes/).

## Sources

- [Coroutines and tasks](https://docs.python.org/3/library/asyncio-task.html), in particular the notes at `create_task` and `gather`
- [Developing with asyncio](https://docs.python.org/3/library/asyncio-dev.html): debug mode
- [Introspecting asyncio programs](https://docs.python.org/3/whatsnew/3.14.html#asyncio-introspection-capabilities)
- [Notes on structured concurrency](https://vorpus.org/blog/notes-on-structured-concurrency-or-go-statement-considered-harmful/) by Nathaniel J. Smith, the idea behind `TaskGroup`
