# Topic 04 — Hard Questions

### Q1: How do you implement a thread-safe Singleton using `__new__`?
**Answer**:
```python
import threading

class ThreadSafeSingleton:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                # Double-checked locking pattern
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
```

---

### Q2: What happens if `__hash__` is defined without `__eq__`, or `__eq__` is defined without `__hash__`?
**Answer**:
- Defining `__eq__` automatically sets `__hash__ = None` on the class, making instances **unhashable** by default to prevent mutating key states while stored in dicts/sets.
- To make a custom class hashable with custom equality, both `__eq__` and `__hash__` must be explicitly defined, and `__hash__` must return a hash code based on immutable attributes.
