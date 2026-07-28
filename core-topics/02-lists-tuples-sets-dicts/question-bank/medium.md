# Topic 02 — Medium Questions

### Q1: Why is `dict.fromkeys(keys, [])` dangerous?
**Answer**:
`dict.fromkeys(keys, default_value)` passes the exact same object reference `default_value` to every key in the dictionary. Mutating the list under one key mutates it for all keys.

```python
d = dict.fromkeys(["a", "b"], [])
d["a"].append(1)
print(d)  # {'a': [1], 'b': [1]} (Shared mutable list reference!)
# Fix: Use dict comprehension: {k: [] for k in ["a", "b"]}
```

---

### Q2: What is the difference between shallow copy (`copy.copy`) and deep copy (`copy.deepcopy`)?
**Answer**:
- **Shallow Copy**: Creates a new outer collection, but populates it with references to the original child objects.
- **Deep Copy**: Recursively copies both the outer container AND all nested child objects.
