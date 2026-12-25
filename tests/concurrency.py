"""Tools that force an interleaving, and time limits that hold for wrong submissions too."""

from __future__ import annotations

import asyncio
import sys
import threading
from collections.abc import Callable, Coroutine
from concurrent.futures import Future, ThreadPoolExecutor, wait
from types import FrameType, ModuleType
from typing import Any


async def within[T](seconds: float, operation: Coroutine[Any, Any, T] | asyncio.Task[T]) -> T:
    """Await an operation with a time limit that holds even if it ignores cancellation.

    asyncio.timeout() cancels the operation and then waits for it. That is not enough here: a
    TaskGroup that is already ending ignores a second cancellation, and wrong code may swallow
    the first one. This function stops waiting and leaves the task to the end of the test.
    """
    task = operation if isinstance(operation, asyncio.Task) else asyncio.create_task(operation)
    await asyncio.wait([task], timeout=seconds)
    assert task.done(), f"still running after {seconds} seconds"
    return await task


def in_thread[T](function: Callable[..., T], *args: object) -> Future[T]:
    """Run a function in a daemon thread, so that a submission that hangs cannot stop the tests."""
    future: Future[T] = Future()

    def run() -> None:
        try:
            result = function(*args)
        except BaseException as error:
            future.set_exception(error)
        else:
            future.set_result(result)

    threading.Thread(target=run, daemon=True).start()
    return future


def look_at_every_line[T](
    subject: ModuleType, action: Callable[[], object], look: Callable[[], T]
) -> list[T]:
    """Run action() in this thread, and call look() in another one before each of its lines.

    Only lines of the submission count. If the submission holds a lock that look() needs, the
    look happens as soon as the lock is free. So look() sees every state that a badly timed
    thread could see.
    """
    looks: list[Future[T]] = []

    with ThreadPoolExecutor(1) as other_thread:

        def trace(frame: FrameType, event: str, _: Any) -> Any:
            if frame.f_code.co_filename != subject.__file__:
                return None
            if event == "line":
                # If the look before this one is still waiting, the submission holds a lock, and
                # there is no point in waiting long. Otherwise, a busy machine may need its time.
                held = bool(looks) and not looks[-1].done()
                looks.append(other_thread.submit(look))
                wait(looks[-1:], timeout=0.01 if held else 0.2)
            return trace

        previous = sys.gettrace()
        sys.settrace(trace)
        try:
            action()
        finally:
            sys.settrace(previous)
    return [future.result() for future in looks]


def interfere_at_every_step(
    subject: ModuleType,
    prepare: Callable[[], tuple[Callable[[], object], Callable[[], object], Callable[[], None]]],
) -> int:
    """Let a second thread interfere once, at every possible moment, each time from the start.

    prepare() creates fresh objects and returns action, other and check. action() runs in this
    thread. Just before its first step, other() runs in a second one; then check() looks at the
    result. The next round does the same before the second step, and so on. A step is one
    bytecode instruction of the submission, so this splits "count += 1", too.

    look_at_every_line() is cheaper, but its other thread acts from the first line on. That
    hides a race that can happen only once, such as creating something twice.
    """
    step = 0
    while True:
        action, other, check = prepare()
        if not _interfere_once(subject, action, other, step):
            return step
        check()
        step += 1


def _interfere_once(
    subject: ModuleType, action: Callable[[], object], other: Callable[[], object], step: int
) -> bool:
    """Run other() before the given step of action(). Return False if there is no such step."""
    seen = 0
    interference: list[Future[object]] = []

    def trace(frame: FrameType, event: str, _: Any) -> Any:
        nonlocal seen
        if frame.f_code.co_filename != subject.__file__:
            return None
        frame.f_trace_opcodes = True
        if event == "opcode":
            if seen == step:
                interference.append(in_thread(other))
                wait(interference, timeout=0.01)  # it may be waiting for a lock that we hold
            seen += 1
        return trace

    previous = sys.gettrace()
    # Python 3.12 sends opcode events only if some frame asked for them before settrace().
    sys._getframe().f_trace_opcodes = True
    sys.settrace(trace)
    try:
        action()
    finally:
        sys.settrace(previous)
    for future in interference:
        future.result(timeout=2)
    return bool(interference)
