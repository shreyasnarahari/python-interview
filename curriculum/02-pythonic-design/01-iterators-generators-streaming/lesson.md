# Iterators, generators, and streaming

**Category: Python language semantics.** An iterator implements `__next__`; an iterable supplies an iterator through `__iter__`. A generator function creates an iterator whose frame suspends at each `yield`.

```python verified
from collections.abc import Iterable, Iterator
from itertools import islice

def batches[T](values: Iterable[T], size: int) -> Iterator[tuple[T, ...]]:
    iterator = iter(values)
    while chunk := tuple(islice(iterator, size)):
        yield chunk

assert list(batches(iter(range(5)), 2)) == [(0, 1), (2, 3), (4,)]
```

A batch uses memory proportional to batch size, not total input length. That is often described as constant memory with respect to input size; state the batch-size dependency when analyzing it precisely.

Generators are one-shot. `yield from` delegates to another iterable, while `.close()` throws `GeneratorExit` at the suspension point. Context managers around resources should enclose the generator's entire intended lifetime.

Prefer iterator-based APIs for streaming inputs. If a caller needs random access or repeated traversal, make that requirement explicit instead of silently materializing an unbounded iterable.
