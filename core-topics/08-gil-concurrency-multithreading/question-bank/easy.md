# Topic 08 — Easy Questions

### Q1: What is the GIL, and why does it exist in CPython?
**Answer**:
The Global Interpreter Lock (GIL) is a mutex in CPython that prevents multiple native OS threads from executing Python bytecode in parallel. It exists because CPython's memory management (`ob_refcnt`) is not thread-safe.

---

### Q2: When is multithreading beneficial in Python despite the GIL?
**Answer**:
During **I/O-bound operations** (network requests, disk reading/writing, database queries). When a thread waits for I/O response, CPython releases the GIL, allowing other threads to run.
