# Topic 02 — Easy Questions

### Q1: What is the time complexity of searching for an element in a `list` vs a `set`?
**Answer**:
- `list`: $O(N)$ linear search (checks every element).
- `set`: $O(1)$ average case hash lookup.

---

### Q2: How do list comprehensions differ from standard `for` loops in terms of execution speed?
**Answer**:
List comprehensions run at C-speed inside CPython because the loop execution and list appends are handled by optimized bytecode instructions (`LIST_APPEND`), avoiding python function/attribute lookup overhead on every iteration.
