# Functions, scope, and annotations

**Category: Python language semantics.** Python resolves names through local, enclosing, global, and built-in scopes. A closure retains cells for enclosing variables that a nested function uses; `nonlocal` rebinds such a variable.

```python verified
from collections.abc import Callable

def counter(start: int = 0) -> Callable[[], int]:
    value = start
    def increment() -> int:
        nonlocal value
        value += 1
        return value
    return increment

first = counter()
second = counter(10)
assert first() == 1
assert second() == 11
```

Annotations describe contracts for static tools and runtime introspection; they do not normally validate arguments. Use `Callable[[Arg], Result]` or modern generic syntax when callable signatures matter.

Use `/` to end positional-only parameters and `*` to begin keyword-only parameters only when they clarify the public API. Avoid `*args`/`**kwargs` when an explicit signature would communicate more.

Late binding in loops occurs when closures read the same cell after the loop changes it. Bind per-iteration values explicitly or create a factory invocation for each closure.
