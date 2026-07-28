# Topic 10 — Medium Questions

### Q1: How do you suppress exceptions inside a context manager's `__exit__` method?
**Answer**:
Return `True` (or a truthy value) from `__exit__()`. If `__exit__` returns `False` or `None`, any exception raised inside the `with` block propagates up the stack.

---

### Q2: What is exception chaining (`raise NewException from orig_err`), and why is it useful?
**Answer**:
It explicitly connects a newly raised exception to the original cause (`__cause__`), preserving the underlying stack trace for debugging while presenting clean domain-level error types to callers.
