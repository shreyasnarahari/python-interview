# Debugging diagnoses and reference repairs

A reference repair satisfies the stated contract; it is not the only acceptable design. Keep the original reproducer and confirm that it fails before applying the repair.

## D1 — `dataclasses.replace` changes the original

`replace` creates a new `Envelope` but copies field references. It does not recursively copy the `headers` dict or `tags` list. Mutating either nested object therefore mutates the state visible through both envelopes. Copy the mutable fields whose ownership is being separated; do not blindly deep-copy a potentially large payload or unrelated object graph.

```python verified
from dataclasses import dataclass, replace


@dataclass
class Envelope:
    payload: str
    headers: dict[str, str]
    tags: list[str]


def for_retry(envelope: Envelope) -> Envelope:
    return replace(
        envelope,
        headers=envelope.headers.copy(),
        tags=envelope.tags.copy(),
    )


original = Envelope("payload", {"source": "a"}, ["new"])
retry = for_retry(original)
retry.headers["attempt"] = "1"
retry.tags.append("retry")
assert original.headers == {"source": "a"}
assert original.tags == ["new"]
assert retry.headers == {"source": "a", "attempt": "1"}
assert retry.tags == ["new", "retry"]
```

An immutable value model using an immutable mapping and tuple can instead make accidental mutation impossible, but conversion costs and the required public API must be considered.

## D2 — Early exit, reused batches, and a file lifetime

The same list is yielded and then cleared, so earlier consumers observe later mutations. Allocating a fresh list after each full yield keeps only the current and previously yielded batches alive according to the consumer's ownership; it does not accumulate batches internally. The file must be wrapped in `with`, and `size` must be checked when iteration first executes the generator body.

```python verified
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def read_batches(path: Path, size: int) -> Iterator[list[str]]:
    if size < 1:
        raise ValueError("size must be positive")
    with path.open(encoding="utf-8") as stream:
        batch: list[str] = []
        for line in stream:
            batch.append(line.rstrip("\n"))
            if len(batch) == size:
                yield batch
                batch = []
        if batch:
            yield batch


with TemporaryDirectory() as directory:
    path = Path(directory) / "events.txt"
    path.write_text("a\nb\nc\n", encoding="utf-8")

    with closing(read_batches(path, 2)) as batches:
        assert list(batches) == [["a", "b"], ["c"]]

    with closing(read_batches(path, 2)) as batches:
        assert next(batches) == ["a", "b"]

    invalid = read_batches(path, 0)
    try:
        next(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("size zero must fail")
    finally:
        invalid.close()
```

The second `closing` block demonstrates the caller-side early-stop contract: exiting the block calls `close()` on the generator, which unwinds its internal `with`. A bare `break` outside such an ownership wrapper is not enough. A thorough regression test can inject a stream that records closure rather than relying on file-descriptor counts.

## D3 — `asyncio.wait` leaves ordering and cleanup behind

`done` is a set, so list construction from it does not preserve input order. On failure, cancelling `pending` only requests cancellation; the function does not await those tasks' cleanup. If the outer task is cancelled while awaiting `asyncio.wait`, the snippet has no cleanup path at all. Calling `task.result()` on a failed task also re-raises without defining how sibling failures are reported.

`TaskGroup` supplies awaited structured cleanup. Indexed result slots restore input order independently of completion order:

```python verified
import asyncio
from collections.abc import Sequence
from typing import Protocol


class Client(Protocol):
    async def fetch(self, key: str) -> str: ...


async def fetch_all(client: Client, keys: Sequence[str]) -> list[str]:
    results: dict[int, str] = {}

    async def fetch_one(index: int, key: str) -> None:
        results[index] = await client.fetch(key)

    async with asyncio.TaskGroup() as group:
        for index, key in enumerate(keys):
            group.create_task(fetch_one(index, key))
    return [results[index] for index in range(len(keys))]


class FakeClient:
    def __init__(self) -> None:
        self.slow_started = asyncio.Event()
        self.slow_cancelled = asyncio.Event()

    async def fetch(self, key: str) -> str:
        if key == "bad":
            await self.slow_started.wait()
            raise LookupError(key)
        if key == "slow":
            self.slow_started.set()
            try:
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                self.slow_cancelled.set()
                raise
        return key.upper()


class SuccessClient:
    async def fetch(self, key: str) -> str:
        if key == "a":
            await asyncio.sleep(0.01)
        return key.upper()


async def main() -> None:
    client = FakeClient()
    try:
        await fetch_all(client, ["slow", "bad"])
    except* LookupError:
        pass
    assert client.slow_cancelled.is_set()
    assert await fetch_all(SuccessClient(), ["a", "b"]) == ["A", "B"]


asyncio.run(main())
```

The caller now observes an exception group for child failures and can use `except*` selectively. Outer cancellation still propagates after child cleanup. For an unbounded input, replace task-per-key creation with a fixed worker set and bounded queue; a semaphore inside unlimited tasks would not bound task memory.

## D4 — Retry changes the typed and runtime API

`Callable[..., R]` accepts any parameter list and the returned `Callable[..., R | None]` discards the original positional/keyword contract. Returning `None` after retries also invents a success-like value: callers cannot distinguish it from a wrapped function whose legitimate result is `None`, and the final exception disappears.

A parameter specification preserves the exact call contract. Re-raising the third `TransientError` preserves failure visibility:

```python verified
from collections.abc import Callable
from functools import wraps


class TransientError(Exception):
    pass


def retry[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        for attempt in range(3):
            try:
                return func(*args, **kwargs)
            except TransientError:
                if attempt == 2:
                    raise
        raise AssertionError("unreachable")

    return wrapper


attempts = 0


@retry
def flaky_scale(value: int, /, *, factor: int = 2) -> int:
    global attempts
    attempts += 1
    if attempts == 1:
        raise TransientError("try again")
    return value * factor


assert flaky_scale(3, factor=4) == 12
assert attempts == 2


@retry
def always_fails() -> None:
    raise TransientError("still unavailable")


try:
    always_fails()
except TransientError:
    pass
else:
    raise AssertionError("final transient failure must propagate")
```

A static fixture should accept `flaky_scale(3, factor=4)` as `int` and reject `flaky_scale(3, factor="4")`. The runtime tests cannot replace those checker fixtures.

## D5 — Quadratic deduplication in an event pipeline

For `n` events and `u` unique IDs, list membership can scan up to `u` entries for each event, producing `O(n × u)` worst-case work. A hash set tracks membership while the list retains first-seen order. Expected lookup work is linear in `n` under normal hashing assumptions, with `O(u)` additional set storage beyond the required `O(u)` output.

```python verified
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    user_id: str
    action: str


def unique_user_ids(events: Iterable[Event]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for event in events:
        if event.user_id not in seen:
            seen.add(event.user_id)
            result.append(event.user_id)
    return result


events = (
    Event(user_id, action)
    for user_id, action in [
        ("u2", "open"),
        ("u1", "open"),
        ("u2", "close"),
    ]
)
assert unique_user_ids(events) == ["u2", "u1"]
assert unique_user_ids(iter(())) == []
```

For a fair comparison, use the same generated data for both versions, check identical outputs, warm up both, interleave repeated runs, and retain samples rather than only the fastest result. Report Python/interpreter version, hardware, input sizes, and duplicate ratios. Include low-cardinality input: the extra set may not win every workload, and the measurements—not a universal “sets are faster” slogan—support adoption.
