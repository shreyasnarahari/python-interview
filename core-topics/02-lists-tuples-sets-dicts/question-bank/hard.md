# Topic 02 — Hard Questions

### Q1: How does CPython handle dictionary resizing during hash collisions?
**Answer**:
When a dictionary's **load factor** exceeds $\frac{2}{3}$, CPython resizes the dictionary (typically doubling capacity or expanding to $4\times$ size for small dicts).
All keys are re-hashed and re-indexed into the new sparse table. During iteration, mutating dictionary keys that trigger a resize raises a `RuntimeError: dictionary changed size during iteration`.

---

### Q2: What happens if two distinct object keys produce the same `hash()` value?
**Answer**:
This is a **hash collision**. CPython detects the collision in the sparse index array using open addressing with pseudo-random probing. If the probe encounters an occupied slot, CPython calls `__eq__()` on the key to verify if it is the identical key; if not, it continues probing until an empty slot or matching key is found.
