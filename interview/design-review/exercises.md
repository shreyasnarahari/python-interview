# Design-review exercises

Review the designs as they exist; do not rewrite the prompt into an easier problem. For each exercise, submit a short decision record with the workload, invariants, rejected alternative, failure modes, and tests. More than one choice can earn full credit when its costs are explicit and its evidence matches the constraints.

## DR1 — Where should NDJSON resource ownership live?

**Competency:** [Stage 2 / Iterators, generators, and streaming](../../curriculum/02-pythonic-design/01-iterators-generators-streaming/README.md); [Stage 2 / Exceptions and context managers](../../curriculum/02-pythonic-design/02-exceptions-context-managers/README.md)

**Project connection:** review after [Project 1](../../projects/01-streaming-cli/README.md) and its mastery gate.

A library must parse newline-delimited JSON lazily, include 1-based line numbers in errors, and let callers stop early. Two APIs are proposed:

```python illustrative
# Design A: the producer acquires the resource.
from collections.abc import Iterator
from pathlib import Path
import json


def read_events_a(path: Path) -> Iterator[dict[str, object]]:
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                yield json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"invalid JSON on line {line_number}") from error
```

```python illustrative
# Design B: the caller supplies and owns a line source.
from collections.abc import Iterable, Iterator
import json


def read_events_b(lines: Iterable[str]) -> Iterator[dict[str, object]]:
    for line_number, line in enumerate(lines, start=1):
        try:
            yield json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"invalid JSON on line {line_number}") from error
```

Review both for (1) a CLI reading one named file and (2) a server adapter receiving lines from an already-open socket. Analyze malformed JSON, a non-object JSON value, consumer failure, early termination, and who can add contextual path/connection information. If you propose a third composed API, identify its additional surface area rather than calling it automatically “cleaner.”

**Expected evidence / rubric (5 points):** one for lazy behavior and type/shape validation beyond `json.loads`; one for precise producer/caller resource ownership; one for early-exit and exception cleanup analysis; one for a context-sensitive choice between A, B, or justified composition; and one for two executable failure tests plus a rejected-alternative rationale.

## DR2 — Throughput versus bounded asynchronous execution

**Competency:** [Stage 4 / Asyncio task lifetimes](../../curriculum/04-concurrency-and-async/03-asyncio-task-lifetimes/README.md); [Stage 4 / Cancellation, backpressure, and context](../../curriculum/04-concurrency-and-async/04-cancellation-backpressure-context/README.md)

**Project connection:** review after [Project 2](../../projects/02-resilient-async-pipeline/README.md), including its cancellation and queue-saturation gates.

Both functions consume the same potentially large asynchronous source. `process` may fail, and output must optionally be retrieved in input order:

```python illustrative
# Design A: materialize awaitables, then gather.
from collections.abc import AsyncIterable


async def run_a(records: AsyncIterable[Record]) -> None:
    await asyncio.gather(*[process(record) async for record in records])
```

```python illustrative
# Design B: bounded queue, one producer, four workers.
from collections.abc import AsyncIterable


async def run_b(records: AsyncIterable[Record]) -> None:
    queue: asyncio.Queue[Record | None] = asyncio.Queue(maxsize=8)

    async def produce() -> None:
        async for record in records:
            await queue.put(record)
        for _ in range(4):
            await queue.put(None)

    async def work() -> None:
        while (record := await queue.get()) is not None:
            await process(record)

    async with asyncio.TaskGroup() as group:
        group.create_task(produce())
        for _ in range(4):
            group.create_task(work())
```

Compare peak task/buffer memory, source backpressure, completion order, ordinary `process` failure, and outer cancellation while the queue is full. Explain why `gather`'s ordinary-exception behavior and `TaskGroup`'s behavior differ. Neither snippet implements ordered results: specify that extension without allowing an unbounded results dictionary for an infinite stream. Also identify when A's simplicity could be acceptable after changing the input contract.

**Expected evidence / rubric (5 points):** one for quantified memory/task bounds; one for failure and cancellation semantics including awaited cleanup; one for backpressure and sentinel-shutdown analysis; one for an ordered-result design with its own memory bound or explicitly finite-input precondition; and one for deterministic failure-injection tests plus a conditional rather than universal recommendation.

## DR3 — Static event types are not runtime validation

**Competency:** [Stage 3 / Advanced static typing](../../curriculum/03-engineering/03-advanced-static-typing/README.md); [Stage 2 / Protocols, generics, and dataclasses](../../curriculum/02-pythonic-design/04-protocols-generics-dataclasses/README.md)

An external event has required `id: str` and `attempt: int` fields. `bool` is not a valid attempt, unknown fields must survive for a downstream plugin, and malformed input needs field-specific errors. Consider these representations:

```python illustrative
# Design A: retain the decoded mapping and assert its static type.
from typing import TypedDict, cast
import json


class EventA(TypedDict):
    id: str
    attempt: int


def parse_a(raw: str) -> EventA:
    return cast(EventA, json.loads(raw))
```

```python illustrative
# Design B: construct a value object and retain extensions separately.
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True)
class EventB:
    id: str
    attempt: int
    extensions: Mapping[str, object]


def parse_b(raw: str) -> EventB:
    decoded = json.loads(raw)
    # Explicit shape/type checks and extension extraction are required here.
    raise NotImplementedError
```

First complete B's parser contract, including rejection of `True` as an attempt and avoidance of shared mutable extension state. Then review A fairly: identify exactly what `cast` does, whether unknown keys exist at runtime, and what changes if the input is an already-validated internal mapping rather than external JSON. Compare error behavior, immutable ownership, plugin compatibility, construction cost, and migration of required fields. “Use a dataclass” or “use a schema library” alone is not a review; if recommending a validator, name the boundary and error-mapping contract it must satisfy.

**Expected evidence / rubric (5 points):** one for explicit runtime shape and exact-type validation; one for unknown-field and mutation ownership behavior; one for an accurate explanation of `TypedDict`/`cast` and trusted versus untrusted inputs; one for migration and operational trade-offs with a rejected alternative; and one for boundary tests covering non-object JSON, missing fields, `bool`, unknown fields, and failed construction.
