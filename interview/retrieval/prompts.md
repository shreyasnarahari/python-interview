# Retrieval prompts

Work closed-book and write a prediction before executing anything. Each exercise is complete only with its listed evidence. Reference explanations are in [answers.md](answers.md).

## R1 — Closure cells in a registry

**Competency:** [Stage 1 / Functions, scope, and annotations](../../curriculum/01-language-semantics/03-functions-scope-annotations/README.md)

A callback registry is built in a loop:

```python illustrative
callbacks = []
for divisor in (2, 3, 5):
    def remainder(value: int, /) -> int:
        return value % divisor
    callbacks.append(remainder)

result = [callback(11) for callback in callbacks]
```

1. Predict `result` without running it.
2. Explain whether each function has its own `divisor` cell and when the name is resolved.
3. Repair the registry with a factory so the public callback signature stays `Callable[[int], int]`. Give one test that distinguishes the repair from the original.

**Expected evidence / rubric (3 points):** one for the exact result, one for an explanation based on closure lookup rather than “Python is weird,” and one for a tested repair that preserves the call signature.

## R2 — A frozen dataclass that still cannot be a key

**Competency:** [Stage 1 / Data structures, equality, and hashing](../../curriculum/01-language-semantics/04-data-structures-equality-hashing/README.md); [Stage 2 / Protocols, generics, and dataclasses](../../curriculum/02-pythonic-design/04-protocols-generics-dataclasses/README.md)

```python illustrative
from dataclasses import dataclass

@dataclass(frozen=True)
class Rule:
    name: str
    tags: list[str]

rule = Rule("retry", ["network", "io"])
weights = {rule: 10}
```

1. Predict where this fails and why `frozen=True` does not make the object deeply immutable.
2. State the equality/hash invariant required of dictionary keys.
3. Change the value model so equal rules have equal hashes and all hash inputs are immutable. Include a lookup using an equal, distinct instance.

**Expected evidence / rubric (3 points):** one for identifying the unhashable list and mutation issue, one for the invariant, and one for executable equality/hash evidence using the repaired model.

## R3 — Generator exhaustion is not the only cleanup path

**Competency:** [Stage 2 / Iterators, generators, and streaming](../../curriculum/02-pythonic-design/01-iterators-generators-streaming/README.md); [Stage 2 / Exceptions and context managers](../../curriculum/02-pythonic-design/02-exceptions-context-managers/README.md)

```python illustrative
from pathlib import Path
from collections.abc import Iterator

def read_lines(path: Path) -> Iterator[str]:
    with path.open(encoding="utf-8") as stream:
        yield from stream

reader = read_lines(path)
first = next(reader)
```

1. When does the `with` block exit on normal exhaustion, parsing failure in the consumer, and explicit `reader.close()`?
2. Does breaking out of `for line in reader:` by itself deterministically close `reader` while the caller still holds that reference?
3. Show a caller-side ownership pattern that closes the generator on an early break. Explain why relying on reference counting or garbage collection is not the contract.

**Expected evidence / rubric (3 points):** one for correct generator suspension/resumption semantics, one for distinguishing loop exit from generator closure, and one for a deterministic cleanup pattern covering early exit and exceptions.

## R4 — Preserve a callable's public signature

**Competency:** [Stage 3 / Advanced static typing](../../curriculum/03-engineering/03-advanced-static-typing/README.md)

This decorator is intended to be transparent to both callers and a strict type checker:

```python illustrative
from functools import wraps

def log_calls(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        print(f"calling {func.__name__}")
        return func(*args, **kwargs)
    return wrapper

@log_calls
def scale(value: int, /, *, factor: int = 2) -> int:
    return value * factor
```

1. Identify the parameter and return-type information lost by the decorator as written.
2. Write a Python 3.12+ annotation using a generic `Callable` parameter specification; do not use `Any` or suppress checking.
3. Give one valid call and one invalid call that a checker should accept and reject respectively. Explain what `@wraps` does—and does not—prove to a static checker.

**Expected evidence / rubric (3 points):** one for the lost contract, one for a precise `ParamSpec`-style generic signature with preserved return type, and one for correct positive/negative static-call fixtures plus the runtime-versus-static distinction.

## R5 — TaskGroup failure and cancellation semantics

**Competency:** [Stage 4 / Asyncio task lifetimes](../../curriculum/04-concurrency-and-async/03-asyncio-task-lifetimes/README.md); [Stage 4 / Cancellation, backpressure, and context](../../curriculum/04-concurrency-and-async/04-cancellation-backpressure-context/README.md)

```python illustrative
import asyncio
from collections.abc import Awaitable, Callable

async def run_all(jobs: list[Callable[[], Awaitable[str]]]) -> None:
    async with asyncio.TaskGroup() as group:
        for job in jobs:
            group.create_task(job())
```

1. If one job raises `LookupError` while siblings are blocked, what happens to the siblings, and what does the caller observe after cleanup?
2. How does outer task cancellation differ from an ordinary child exception?
3. Why does this API not bound the number of live tasks, and why does `TaskGroup` not provide result ordering for you?
4. Sketch a caller boundary that handles only `LookupError` by exception type without accidentally swallowing cancellation.

**Expected evidence / rubric (4 points):** one for sibling cancellation and awaited cleanup, one for exception-group versus outer-cancellation behavior, one for the missing backpressure/result contract, and one for type-selective `except*` handling that does not catch `CancelledError`.
