# Topic 12 — Medium Questions

### Q1: Why is local variable access (`LOAD_FAST`) faster than global variable access (`LOAD_GLOBAL`) in Python bytecode?
**Answer**:
- `LOAD_FAST` fetches local variables from a fixed-size C array on the frame using integer index offsets ($O(1)$ direct array index lookup).
- `LOAD_GLOBAL` performs dictionary bucket lookups on `globals()` and `builtins()` namespaces.

---

### Q2: What fields are contained in a Python Code Object (`__code__`)?
**Answer**:
- `co_code`: The raw bytecode bytes sequence.
- `co_consts`: Tuple of constants used in the code block.
- `co_varnames`: Tuple of local variable names.
- `co_names`: Tuple of global/attribute names referenced.
- `co_stacksize`: Maximum evaluation stack depth required.
