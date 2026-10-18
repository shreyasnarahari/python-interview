# Exceptions and context managers

**Category: Python language semantics.** Context managers define resource lifetime through `__enter__`/`__exit__` or `@contextmanager`. Cleanup must run on normal completion and exceptional exit.

```python verified
from collections.abc import Iterator
from contextlib import contextmanager

events: list[str] = []

@contextmanager
def resource() -> Iterator[str]:
    events.append("acquire")
    try:
        yield "resource"
    finally:
        events.append("release")

try:
    with resource():
        raise ValueError("failure")
except ValueError:
    pass
assert events == ["acquire", "release"]
```

`raise NewError(...) from error` sets an explicit cause. `finally` is for cleanup, not for hiding the original exception. A generator-based context manager should normally re-raise exceptions rather than suppress them accidentally.

Atomic replacement requires a temporary file in the destination filesystem, a successful close, and then an atomic `os.replace`/`Path.replace`. On failure, remove the temporary file while preserving the destination.

Exception groups and `except*` (Python 3.11+) are useful for concurrent failures; match only the exception types the code can genuinely handle.
