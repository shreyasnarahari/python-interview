# Topic 14 — Easy Questions

### Q1: What is the difference between `tottime` and `cumtime` in `cProfile` output?
**Answer**:
- `tottime`: Total time spent inside the function *excluding* time spent in sub-functions called by it.
- `cumtime`: Cumulative time spent inside the function *including* all sub-functions and child calls.

---

### Q2: What module is used to benchmark tiny snippets of Python code?
**Answer**:
The `timeit` standard library module (`timeit.timeit("...", number=1000)`).
