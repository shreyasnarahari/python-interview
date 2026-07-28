# Topic 05 — Easy Questions

### Q1: Why should you use `@functools.wraps` inside custom decorators?
**Answer**:
Without `@functools.wraps`, the wrapped function loses its original metadata (`__name__`, `__doc__`, `__annotations__`), taking on the wrapper function's name instead. `@functools.wraps` copies metadata and sets `__wrapped__`.

---

### Q2: Can a class be used as a decorator?
**Answer**:
Yes. Any callable object can be a decorator. A class implementing `__call__(self, *args, **kwargs)` can wrap function calls.

```python
class CountCalls:
    def __init__(self, func):
        self.func = func
        self.num_calls = 0

    def __call__(self, *args, **kwargs):
        self.num_calls += 1
        return self.func(*args, **kwargs)
```
