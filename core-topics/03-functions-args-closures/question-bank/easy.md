# Topic 03 — Easy Questions

### Q1: What does `*args` and `**kwargs` mean in a function signature?
**Answer**:
- `*args` collects any number of extra positional arguments into a `tuple`.
- `**kwargs` collects any number of extra keyword arguments into a `dict`.

---

### Q2: What are positional-only (`/`) and keyword-only (`*`) parameters in Python 3.8+?
**Answer**:
- Parameters before `/` must be passed positionally.
- Parameters after `*` must be passed as keyword arguments (`key=value`).

```python
def example(pos_only, /, standard, *, kw_only):
    pass

# example(1, standard=2, kw_only=3)  --> Valid
# example(pos_only=1, standard=2, kw_only=3) --> TypeError!
```
