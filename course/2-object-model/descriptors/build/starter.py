"""Three descriptors' worth of work: a lazy attribute, a checked field, and a small mapper.

Build them in this order. The tests are named after the parts, so you can run one part alone:

    uv run pytest --subject=work course/2-object-model/descriptors/build -k lazy
"""

from collections.abc import Callable
from typing import Any, Self, overload


class Lazy[T]:
    """Compute an attribute when it is first read, and remember it.

    class Report:
        @Lazy
        def rows(self) -> list[str]: ...

    - The function runs once per instance, whatever it returns. None is a result, too.
    - After "del report.rows", the next read computes again. "report.rows = [...]" sets the value.
    - A Lazy attribute never keeps an instance alive.
    - Reading it on the class returns the Lazy object.
    - One Lazy object under two names in a class raises TypeError in the class statement. Both
      names would otherwise fight over one remembered value.
    """

    def __init__(self, compute: Callable[[Any], T]) -> None:
        raise NotImplementedError

    def __set_name__(self, owner: type, name: str) -> None:
        raise NotImplementedError

    @overload
    def __get__(self, instance: None, owner: type) -> Self: ...
    @overload
    def __get__(self, instance: object, owner: type) -> T: ...
    def __get__(self, instance: object | None, owner: type) -> Self | T:
        raise NotImplementedError


class Condition:
    """A test on the fields of a model, such as User.age > 30.

    - matches(obj) says whether an object passes. It raises AttributeError if a field that it
      needs is not set.
    - sql() returns the text and the values separately: ("age > ?", [30]). The operators are
      =, !=, <, <=, > and >=. A value never appears in the text.
    - a & b, a | b and ~a combine conditions. Their texts are "(a AND b)", "(a OR b)" and
      "(NOT a)", with the values in the order in which they appear in the text.
    - A condition has no truth value: bool(condition) raises TypeError. Otherwise
      "User.age > 30 and User.name == 'ada'" would silently drop its first half.
    """

    def matches(self, obj: object) -> bool:
        raise NotImplementedError

    def sql(self) -> tuple[str, list[object]]:
        raise NotImplementedError


class Field[T]:
    """An attribute that accepts only values of one type.

    class User(Model):
        name = Field(str)
        age = Field(int, check=lambda age: age >= 0)

    On an instance:
    - Each instance has its own value. A field that was never set raises AttributeError, and so
      does one that was deleted.
    - A value must be exactly of the given type, so True is not an int here. Otherwise the
      assignment raises TypeError. If check(value) is false, it raises ValueError. Both messages
      contain the class and the field, such as "User.age". The old value stays.

    On the class:
    - User.age returns the Field, which can be a key in a dict.
    - User.age > 30 returns a Condition. So do ==, !=, <, <= and >=, and 30 < User.age. A value of
      the wrong type raises TypeError.
    """

    def __init__(self, kind: type[T], *, check: Callable[[T], bool] | None = None) -> None:
        raise NotImplementedError


class Model:
    """Base class for objects with fields.

    - User(name="ada", age=36) sets fields through their checks. Fields may be left out. A name
      that is not a field raises TypeError.
    - User.fields() returns the names of all fields in the order of their definition, those of
      base classes first. A field that is redefined in a subclass keeps its place.
    """

    def __init__(self, **values: Any) -> None:
        raise NotImplementedError

    @classmethod
    def fields(cls) -> list[str]:
        raise NotImplementedError
