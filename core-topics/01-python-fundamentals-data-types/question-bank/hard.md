# Topic 01 — Hard Questions

### Q1: Can a tuple containing a list be used as a dictionary key or set element?
**Answer**:
No. Dictionary keys and set elements must be **hashable** (must implement `__hash__()` returning a constant integer across its lifetime).
While a `tuple` is immutable, if it contains an unhashable element like a `list`, attempting to hash the tuple raises a `TypeError: unhashable type: 'list'`.

```python
t = (1, [2, 3])
# hash(t)  --> TypeError: unhashable type: 'list'
# d = {t: "val"} --> TypeError: unhashable type: 'list'
```

---

### Q2: What happens internally when executing `t = ([],); t[0].append(1)` vs `t[0] += [1]`?
**Answer**:
- `t[0].append(1)` succeeds! The list inside the tuple is mutated in place.
- `t[0] += [1]` **both mutates the list AND raises a `TypeError`**!
  - Step 1: `+=` calls `__iadd__()` on the list, appending `1` to the list in memory.
  - Step 2: `+=` attempts to assign the result back to `t[0]`. Since tuples are immutable, the assignment step fails with `TypeError: 'tuple' object does not support item assignment`.

```python
t = ([],)
try:
    t[0] += [1]
except TypeError as e:
    print("Caught error:", e)
print(t)  # Output: ([1],) -- The list was actually modified!
```
