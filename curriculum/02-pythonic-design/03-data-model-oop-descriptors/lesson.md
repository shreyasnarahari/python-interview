# Data model, OOP, and descriptors

**Category: Python language semantics.** Dunder methods define how objects participate in syntax and protocols. A descriptor customizes attribute access through `__get__`, `__set__`, or `__delete__`.

```python verified
class Stored:
    def __set_name__(self, owner: type, name: str) -> None:
        self.name = "_" + name
    def __get__(self, instance: object | None, owner: type) -> object:
        if instance is None:
            return self
        return getattr(instance, self.name)
    def __set__(self, instance: object, value: object) -> None:
        setattr(instance, self.name, value)

class Record:
    value = Stored()

record = Record()
record.value = 42
assert record.value == 42
```

A data descriptor defines `__set__` or `__delete__` and normally takes precedence over an instance dictionary entry of the same public name. A non-data descriptor is overridden by that entry. Functions are non-data descriptors, which is how attribute access creates bound methods.

`@property` is appropriate for one class-specific attribute. A custom descriptor is useful when the same behavior is reused across classes. Prefer explicit attributes or dataclasses when neither requires reusable access logic.

Method resolution order determines inheritance lookup; it does not eliminate the need to design clear cooperative `super()` calls. Avoid multiple inheritance merely to share utilities.
