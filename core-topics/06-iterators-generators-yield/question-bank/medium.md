# Topic 06 — Medium Questions

### Q1: Explain how `.send()` works on a generator.
**Answer**:
The `.send(value)` method resumes generator execution and sends `value` into the generator function as the result of the current `yield` expression.
Note: The generator must be initialized ("primed") by calling `next(gen)` or `.send(None)` before sending a non-None value.

```python
def receiver():
    val = yield "ready"
    yield f"Received: {val}"

r = receiver()
print(next(r))         # "ready" (primed)
print(r.send("hello")) # "Received: hello"
```
