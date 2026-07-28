# Topic 04 — Medium Questions

### Q1: Explain how `__slots__` improves memory efficiency and performance.
**Answer**:
Without `__slots__`, every object instance maintains a `__dict__` attribute dictionary.
Defining `__slots__ = ('name', 'age')`:
1. Suppresses the creation of instance `__dict__` and `__weakref__`.
2. Allocates instance descriptors directly inside a C array struct, reducing RAM usage by ~70%.
3. Slightly accelerates attribute access speed by bypassing dictionary hashing lookups.

---

### Q2: What is the Diamond Problem in multiple inheritance, and how does Python solve it?
**Answer**:
The Diamond Problem occurs when a class `D` inherits from `B` and `C`, both of which inherit from `A`. If `B` and `C` override a method in `A`, ambiguity arises over which method `D` should invoke.
Python resolves this using **C3 Linearization** to construct a deterministic, monotonic **Method Resolution Order (MRO)** array that visits parent classes in top-down, left-to-right order without duplicate calls.
