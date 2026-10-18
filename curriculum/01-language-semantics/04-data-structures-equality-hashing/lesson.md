# Data structures, equality, and hashing

**Category: Python language semantics.** Objects that compare equal and participate in hashing must have equal hash values. A key's hash and equality-relevant state must remain stable while the key is stored in a dict or set.

```python verified
assert hash(1) == hash(1.0)
assert 1 == 1.0
assert len({1, 1.0}) == 1

words = ["b", "a", "b"]
seen = set()
ordered = []
for word in words:
    if word not in seen:
        seen.add(word)
        ordered.append(word)
assert ordered == ["b", "a"]
```

Average constant-time hash lookup does not make every set or dict operation constant-time. Insertion, iteration, union, and resizing have different costs; hashing the key itself may also depend on key size.

Lists provide ordered, mutable sequences. Tuples provide fixed-length records but may contain mutable objects. Sets and dicts require hashable keys; immutability alone is not the complete equality/hash contract.

Choose data structures from operations and invariants first. CPython table layouts and growth strategies belong in a versioned implementation lesson, not in the portable complexity contract.
