# Microsoft — Python Engineering & API Architecture Questions

## Company Focus & Interview Philosophy
Microsoft tests Python developers on **static type analysis (`typing` module)**, **clean API interfaces (`Protocol`)**, **async IO processing**, and **robust exception handling**.

---

## Question 1: Structural Subtyping & Generic Cache Protocol (Typing & Protocols)
**Difficulty**: Intermediate  
**Round**: API & Framework Architecture  

### Question
Define a generic `CacheProtocol[K, V]` using `typing.Protocol` and `TypeVar`. Implement a compliant `DictCache` class that satisfies the protocol statically without explicit inheritance.

### Detailed Technical Explanation
Python 3.8+ introduced `typing.Protocol` (PEP 544), enabling **Structural Subtyping** (static duck typing). Unlike `abc.ABC` where classes must inherit explicitly, any class implementing the method signatures defined in a `Protocol` automatically satisfies type checks in `mypy` or `pyright`.

### Verified Solution
```python
from typing import Protocol, TypeVar, Optional, Any

K = TypeVar('K')
V = TypeVar('V')

class CacheProtocol(Protocol[K, V]):
    def get(self, key: K) -> Optional[V]:
        ...
    def set(self, key: K, value: V) -> None:
        ...

class DictCache:  # NO explicit inheritance from CacheProtocol!
    def __init__(self):
        self._store: dict[Any, Any] = {}

    def get(self, key: Any) -> Optional[Any]:
        return self._store.get(key)

    def set(self, key: Any, value: Any) -> None:
        self._store[key] = value

def load_data(cache: CacheProtocol[str, int]) -> None:
    cache.set("item_1", 100)

# Verification Tests
c = DictCache()
load_data(c)
assert c.get("item_1") == 100
```

---

## Question 2: Custom Retry Decorator Factory (Decorators & Exceptions)
**Difficulty**: Intermediate  
**Round**: Middleware & Reliability  

### Question
Write a parameterized decorator factory `@retry(max_attempts=3, delay=0.1)` that catches exceptions and retries function execution up to `max_attempts` times before re-raising the final exception.

### Detailed Technical Explanation
A 3-tier decorator structure:
1. Outer function accepts decorator options (`max_attempts`, `delay`).
2. Middle function accepts target function.
3. Inner wrapper catches exceptions, sleeps, and retries. Using `@functools.wraps(func)` preserves function metadata (`__name__`, `__doc__`).

### Verified Solution
```python
import functools
import time
from typing import Callable, Any

def retry(max_attempts: int = 3, delay: float = 0.01) -> Callable:
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts:
                        time.sleep(delay)
            raise last_exception  # Re-raise final error if all attempts fail
        return wrapper
    return decorator

# Verification Tests
attempts = 0
@retry(max_attempts=3, delay=0.001)
def flaky_api():
    global attempts
    attempts += 1
    if attempts < 2:
        raise ConnectionError("Temporary glitch")
    return "SUCCESS"

assert flaky_api() == "SUCCESS"
assert attempts == 2
```
