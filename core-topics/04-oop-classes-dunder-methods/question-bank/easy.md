# Topic 04 — Easy Questions

### Q1: What is the difference between `@classmethod` and `@staticmethod`?
**Answer**:
- `@classmethod`: Receives the class (`cls`) as its implicit first argument. Can access and modify class state.
- `@staticmethod`: Receives no implicit first argument (neither `self` nor `cls`). Behaves like a standard utility function bound to the class namespace.

---

### Q2: What is the difference between `__str__` and `__repr__`?
**Answer**:
- `__str__`: Intended to be readable for end users (`print(obj)`).
- `__repr__`: Intended to be unambiguous for developers (`repr(obj)`). Ideally, `eval(repr(obj)) == obj`. If `__str__` is omitted, Python falls back to `__repr__`.
