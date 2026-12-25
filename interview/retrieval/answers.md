# Retrieval reference answers

These are comparison notes, not scripts to memorize. After comparing, repeat the prompt with a changed contract as required by the [rules for gates](../../docs/assessment-rubrics.md#rules-for-gates).

## R1 — Closure cells in a registry

`result` is `[1, 1, 1]`. All three functions close over the same loop-variable cell. Their bodies resolve `divisor` when called, after the loop has left it bound to `5`, so each computes `11 % 5`.

A factory invocation creates a separate scope and cell for each divisor:

```python verified
from collections.abc import Callable, Iterable


def make_remainder(divisor: int) -> Callable[[int], int]:
    def remainder(value: int, /) -> int:
        return value % divisor

    return remainder


def build_callbacks(divisors: Iterable[int]) -> list[Callable[[int], int]]:
    return [make_remainder(divisor) for divisor in divisors]


callbacks = build_callbacks((2, 3, 5))
assert [callback(11) for callback in callbacks] == [1, 2, 1]
```

Binding `divisor` as a default can also capture its current value, but exposes an extra parameter unless the signature is hidden behind another wrapper. The factory makes the intended public signature explicit.

## R2 — A frozen dataclass that still cannot be a key

The dictionary display raises `TypeError` when it hashes `rule`: the generated dataclass hash tries to hash `tags`, and `list` is unhashable. `frozen=True` prevents assignment to the fields through the dataclass API; it neither converts the list nor stops mutation through `rule.tags.append(...)`.

If two objects compare equal, they must have the same hash. An object's hash and every value used by equality must remain stable for as long as it is used as a key. A tuple supplies immutable, hashable contents here, assuming its strings remain unchanged:

```python verified
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    name: str
    tags: tuple[str, ...]


rule = Rule("retry", ("network", "io"))
weights = {rule: 10}
equal_rule = Rule("retry", ("network", "io"))
assert rule is not equal_rule
assert rule == equal_rule
assert hash(rule) == hash(equal_rule)
assert weights[equal_rule] == 10
```

The annotation alone does not validate runtime callers. At an untyped boundary, normalize and validate `tags` before constructing the value object.

## R3 — Generator exhaustion is not the only cleanup path

Calling the generator function does not run its body. The first `next` enters the `with` and advances to a yield; the generator and its `with` are then suspended. Exhaustion resumes the body, leaves the `with`, and closes the file. If the consumer throws while processing a yielded line, that exception is not automatically thrown into the generator merely because it occurred in the consumer.

`reader.close()` raises `GeneratorExit` at the suspension point, so the `with` exits during generator cleanup. An exception raised inside the generator body likewise unwinds the `with`.

Breaking from a `for` loop does not itself call `close()` on the iterator. Keep ownership explicit when stopping early:

```python illustrative
from contextlib import closing

with closing(read_lines(path)) as reader:
    for line in reader:
        if should_stop(line):
            break
        process(line)
```

`closing` calls `reader.close()` on break or exception, and the generator's `with` closes the file. Destruction may also eventually clean up in a particular interpreter, but prompt reference counting is a CPython implementation behavior, not a portable resource-management contract.

## R4 — Preserve a callable's public signature

Without annotations on `log_calls` and `wrapper`, strict checking cannot preserve `scale`'s positional-only `value`, keyword-only `factor`, or `int` return type. `Callable[..., R]` keeps the return type and gives up the parameters.

Two type parameters are needed: one that stands for all parameters of the function together, and one for its result. Both appear in the type of the argument and in the type of what the decorator returns, and `wrapper` has to pass its own `*args` and `**kwargs` on with the first one. The [typing unit](../../course/3-engineering/typing/) explains the notation with a decorator that removes a parameter, and its diagnose task checks an answer to this prompt with a strict checker.

A valid fixture is `scale(3, factor=4)` with inferred type `int`; `scale(3, factor="4")` must be rejected. Also test that omitting the required positional argument is rejected. `@wraps` updates runtime metadata such as `__name__`, `__doc__`, and `__wrapped__`; it does not repair incomplete static annotations.

## R5 — TaskGroup failure and cancellation semantics

On a child's ordinary `LookupError`, `TaskGroup` cancels the other unfinished children and waits for all of them to finish cleanup. The `async with` then raises an exception group containing the child failure; it does not silently return or simply rethrow a lone `LookupError`. Use `except* LookupError` at a boundary that can handle that type. Unhandled members continue to propagate, and this handler does not turn `CancelledError` into an ordinary handled exception.

Outer cancellation is a control-flow request, not the same as one child failing. The group cancels its children and waits for cleanup; outer cancellation normally continues to propagate rather than being converted into a handled `LookupError` branch. Cleanup code must therefore await cancellable operations deliberately and must not catch-and-ignore `CancelledError`.

The snippet creates one task per list element immediately, so a large list means a large live-task set. A semaphore could limit an operation inside those tasks but would not bound task count; use a fixed worker set and bounded queue when that is the contract. The group also stores no indexed results: tasks must publish results explicitly, and the API must define ordering independently of completion order.
