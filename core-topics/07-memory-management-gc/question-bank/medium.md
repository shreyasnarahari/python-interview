# Topic 07 — Medium Questions

### Q1: Why can reference counting fail to deallocate memory, and how does CPython handle it?
**Answer**:
Reference counting fails when objects contain **circular references** (e.g., `A` references `B` and `B` references `A`). When external pointers to `A` and `B` are deleted, their `ob_refcnt` remains 1.
CPython handles this via its generational garbage collector, which periodically scans container objects, calculates internal reference counts, and frees unreferenced cycles.

---

### Q2: When should you use `weakref.WeakValueDictionary`?
**Answer**:
When building in-memory caches where values should be automatically removed from the dictionary as soon as no other active references to them exist in the application, preventing memory leaks.
