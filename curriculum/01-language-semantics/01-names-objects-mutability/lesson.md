# Names, objects, and mutability

**Category: Python language semantics.** A name is bound to an object; assignment rebinds a name, while a mutating method changes an object. Argument passing gives the function a new local binding to the same object.

```python verified
values = [1]
alias = values
copy = values.copy()
alias.append(2)
assert values == [1, 2]
assert copy == [1]
```

Rebinding a parameter does not rebind the caller's name. Mutating the parameter's object can be visible through every other reference to that object.

`id()` reports an object's identity, but numeric identity values and caching behavior are interpreter details. Use `is` for identity and singleton sentinels such as `None`; use `==` for value equality.

Default arguments are evaluated when the function definition executes. Prefer `None` as a sentinel and create a fresh mutable object inside the function.

A shallow copy duplicates the container, not necessarily its nested objects. Choose copying based on ownership: often the clearest fix is to avoid mutation or make one component responsible for it.
