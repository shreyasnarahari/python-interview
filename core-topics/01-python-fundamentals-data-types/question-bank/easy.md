# Topic 01 — Easy Questions

### Q1: What is the difference between `==` and `is` in Python?
**Answer**: 
`==` checks for **equality of values** by executing the object's `__eq__()` method. 
`is` checks for **identity of memory addresses** (`id(a) == id(b)`).

```python
a = [1, 2, 3]
b = [1, 2, 3]
print(a == b)  # True (values are equal)
print(a is b)  # False (two distinct list instances in memory)
```

---

### Q2: Is Python dynamically typed or statically typed? Is it strongly typed or weakly typed?
**Answer**:
Python is **dynamically typed** (type checking happens at runtime, variable names do not have fixed types) and **strongly typed** (implicit conversions between incompatible types are disallowed, e.g., `"2" + 2` raises a `TypeError`).

---

### Q3: What are the primary immutable built-in data types in Python?
**Answer**:
`int`, `float`, `bool`, `str`, `tuple`, `frozenset`, and `bytes`.
