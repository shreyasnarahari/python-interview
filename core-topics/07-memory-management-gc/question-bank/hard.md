# Topic 07 — Hard Questions

### Q1: Explain PyMalloc's block, pool, and arena memory hierarchy.
**Answer**:
CPython's PyMalloc allocates memory for small objects ($\le 512$ bytes):
- **Arenas**: 256 KB memory chunks allocated from OS `malloc()`.
- **Pools**: 4 KB blocks inside Arenas designated for specific size classes (aligned to 8/16 byte multiples).
- **Blocks**: Individual slots allocated for objects inside Pools.
PyMalloc avoids OS context switches and fragmenting the C heap for millions of short-lived Python objects.
