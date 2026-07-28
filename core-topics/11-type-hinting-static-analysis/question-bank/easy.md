# Topic 11 — Easy Questions

### Q1: Does CPython enforce type hints at runtime?
**Answer**:
No. CPython stores annotations in `__annotations__` dictionaries but ignores them during bytecode evaluation. Type hints are analyzed statically by tools like `mypy` or `pyright`.

---

### Q2: What is the difference between `Union[int, str]` and `Optional[int]`?
**Answer**:
- `Union[int, str]`: Value can be either an `int` or a `str`.
- `Optional[int]`: Value can be an `int` or `None`.
