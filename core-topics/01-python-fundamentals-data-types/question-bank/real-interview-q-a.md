# Topic 01 — Real Interview Questions & Answers

### Company Tags: Google, Amazon, Meta

#### Q1 [Google]: Write a function `is_hashable(obj)` that safely checks if an object can be used as a dict key without raising an exception.
```python
def is_hashable(obj) -> bool:
    try:
        hash(obj)
        return True
    except TypeError:
        return False

# Verification
assert is_hashable(42) is True
assert is_hashable("hello") is True
assert is_hashable((1, 2)) is True
assert is_hashable([1, 2]) is False
assert is_hashable((1, [2])) is False
```

#### Q2 [Amazon]: Explain how string interning works and how to force string interning manually in Python.
```python
import sys

# Manually interning strings forces CPython to place them in the global interned dict
s1 = sys.intern("custom_long_string_identifier_123")
s2 = sys.intern("custom_long_string_identifier_123")

print(s1 is s2)  # Always True (O(1) pointer comparison)
```
