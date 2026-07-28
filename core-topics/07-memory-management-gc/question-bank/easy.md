# Topic 07 — Easy Questions

### Q1: Does the `del` keyword immediately free memory in Python?
**Answer**:
Not necessarily. `del variable_name` removes the name binding from the namespace and decrements the object's reference count (`ob_refcnt`). Memory is freed immediately **only if the reference count drops to 0**.

---

### Q2: What are the three generations in Python's garbage collector?
**Answer**:
Generation 0 (youngest objects, collected most frequently), Generation 1, and Generation 2 (oldest objects, collected least frequently).
