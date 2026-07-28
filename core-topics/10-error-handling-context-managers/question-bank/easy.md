# Topic 10 — Easy Questions

### Q1: What is the purpose of the `else` block in a `try-except` statement?
**Answer**:
The `else` block executes **only if the code inside the `try` block ran without raising any exceptions**. It separates risk-prone operations (in `try`) from follow-up logic that requires successful completion.

---

### Q2: What dunder methods must a class implement to support the `with` statement?
**Answer**:
`__enter__(self)` and `__exit__(self, exc_type, exc_val, exc_tb)`.
