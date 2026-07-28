# Topic 14 — Medium Questions

### Q1: Why are local variable lookups faster than global variable lookups inside tight loops?
**Answer**:
Local variables are fetched via `LOAD_FAST` using integer offsets into a fixed C array on the frame stack ($O(1)$ direct offset). Global variables require `LOAD_GLOBAL`, which performs dictionary hashtable lookups on `globals()` and `builtins()` namespaces.

---

### Q2: How does `tracemalloc` assist in detecting memory leaks?
**Answer**:
`tracemalloc` captures memory allocation snapshots over time. By comparing two snapshots (`snapshot2.compare_to(snapshot1, 'lineno')`), developers can identify line numbers allocating memory blocks that fail to be garbage-collected.
