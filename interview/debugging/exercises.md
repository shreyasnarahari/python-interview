# Debugging exercises

For each defect, first write a deterministic reproducer and state the violated contract. Only then open [diagnoses.md](diagnoses.md). A repair is incomplete without a regression test that fails on the original code.

## D1 — `dataclasses.replace` changes the original

**Competency:** [Stage 1 / Names, objects, and mutability](../../curriculum/01-language-semantics/01-names-objects-mutability/README.md); [Stage 1 / Data structures, equality, and hashing](../../curriculum/01-language-semantics/04-data-structures-equality-hashing/README.md)

A retry path is supposed to leave the original envelope untouched so another worker can process it:

```python illustrative
from dataclasses import dataclass, replace

@dataclass
class Envelope:
    payload: str
    headers: dict[str, str]
    tags: list[str]


def for_retry(envelope: Envelope) -> Envelope:
    retry = replace(envelope)
    retry.headers["attempt"] = "1"
    retry.tags.append("retry")
    return retry
```

After `for_retry(original)`, both objects have the new header and tag. Diagnose the aliasing, repair the function without deep-copying `payload`, and explain when a whole-object deep copy would hide rather than clarify ownership.

**Expected evidence / rubric (3 points):** one for a reproducer showing both shared nested objects, one for a minimal copy/ownership repair, and one for assertions that the retry changes while the original's headers and tags remain unchanged.

## D2 — Early exit, reused batches, and a file lifetime

**Competency:** [Stage 2 / Iterators, generators, and streaming](../../curriculum/02-pythonic-design/01-iterators-generators-streaming/README.md); [Stage 2 / Exceptions and context managers](../../curriculum/02-pythonic-design/02-exceptions-context-managers/README.md)

The function must yield independent batches, retain only one batch, reject `size < 1`, and close the file on exhaustion or deterministic early closure:

```python illustrative
from pathlib import Path
from collections.abc import Iterator


def read_batches(path: Path, size: int) -> Iterator[list[str]]:
    stream = path.open(encoding="utf-8")
    batch: list[str] = []
    for line in stream:
        batch.append(line.rstrip("\n"))
        if len(batch) == size:
            yield batch
            batch.clear()
    if batch:
        yield batch
```

There are at least three defects: yielded batches can change after consumption, the short-final-batch behavior interacts with list reuse, and the file has no deterministic cleanup path. A caller that merely breaks from a loop adds another ownership question. Repair both producer and caller-side early-exit usage without materializing the input.

**Expected evidence / rubric (4 points):** one for explaining list identity and `clear`, one for `with`-based file ownership plus `size` validation, one for explicit generator closure on early exit, and one for tests covering independent batches, a short final batch, invalid size, and closure after an early stop.

## D3 — `asyncio.wait` leaves ordering and cleanup behind

**Competency:** [Stage 4 / Asyncio task lifetimes](../../curriculum/04-concurrency-and-async/03-asyncio-task-lifetimes/README.md); [Stage 3 / Testing and debugging](../../curriculum/03-engineering/01-testing-debugging/README.md)

For at most 32 keys, this API must return results in input order. On failure or outer cancellation, every child must finish cleanup before the API exits:

```python illustrative
import asyncio
from typing import Protocol


class Client(Protocol):
    async def fetch(self, key: str) -> str: ...


async def fetch_all(client: Client, keys: list[str]) -> list[str]:
    tasks = [
        asyncio.create_task(client.fetch(key))
        for key in keys
    ]
    done, pending = await asyncio.wait(
        tasks, return_when=asyncio.FIRST_EXCEPTION
    )
    for task in pending:
        task.cancel()
    return [task.result() for task in done]
```

Identify what happens on all-success, one-failure, and outer-cancellation paths. Repair with structured concurrency while retaining input order. State the new exception contract and why this repair alone would not bound an arbitrarily large key collection.

**Expected evidence / rubric (4 points):** one for the unordered `done` set, one for unawaited cancelled tasks and missing outer-cancellation cleanup, one for an ordered `TaskGroup` repair with explicit exception-group behavior, and one for deterministic tests using gates/events rather than timing sleeps to prove sibling cleanup.

## D4 — Retry changes the typed and runtime API

**Competency:** [Stage 3 / Advanced static typing](../../curriculum/03-engineering/03-advanced-static-typing/README.md); [Stage 3 / Testing and debugging](../../curriculum/03-engineering/01-testing-debugging/README.md)

The decorator should retry only `TransientError`, at most three attempts, preserve the wrapped callable's signature and return type, and re-raise the final failure:

```python illustrative
from collections.abc import Callable
from functools import wraps


class TransientError(Exception):
    pass


def retry[R](func: Callable[..., R]) -> Callable[..., R | None]:
    @wraps(func)
    def wrapper(*args: object, **kwargs: object) -> R | None:
        for _ in range(3):
            try:
                return func(*args, **kwargs)
            except TransientError:
                pass
        return None

    return wrapper
```

Find both the static contract erosion and the runtime value/error ambiguity. Repair with Python 3.12+ generic function syntax, without `Any`, and provide valid and invalid static-call fixtures. Verify one-call success, transient-then-success, and final-failure paths.

**Expected evidence / rubric (4 points):** one for the lost parameter specification, one for explaining why `R | None` makes a legitimate `None` and exhausted retries indistinguishable, one for a precise generic repair that re-raises, and one for runtime tests plus positive/negative checker fixtures.

## D5 — Quadratic deduplication in an event pipeline

**Competency:** [Stage 5 / Profiling and benchmarking](../../curriculum/05-cpython-and-performance/04-profiling-and-benchmarking/README.md); [Stage 2 / Iterators, generators, and streaming](../../curriculum/02-pythonic-design/01-iterators-generators-streaming/README.md)

This pipeline preserves first-seen user order, accepts one-shot iterables, and returns a list because callers randomly access the result:

```python illustrative
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    user_id: str
    action: str


def unique_user_ids(events: Iterable[Event]) -> list[str]:
    result: list[str] = []
    for event in events:
        if event.user_id not in result:
            result.append(event.user_id)
    return result
```

Profiling shows most time in this function for high-cardinality input. Explain the asymptotic defect, repair it without changing order or requiring two passes, and design a fair before/after measurement. Do not claim a constant-time hash lookup guarantee or use a single timing threshold as the correctness test.

**Expected evidence / rubric (4 points):** one for the `O(n × u)` membership analysis with `u` unique IDs, one for an order-preserving set-plus-list repair with stated auxiliary memory, one for correctness tests with duplicates and a one-shot input, and one for repeated benchmark methodology with warm-up, equivalent outputs, input distributions, and interpreter details.
