# rejected by: test_lazy_does_not_keep_instances_alive
import operator
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Self, overload


class Lazy[T]:
    """Compute an attribute when it is first read, and remember it."""

    def __init__(self, compute: Callable[[Any], T]) -> None:
        self._compute = compute
        self._name: str | None = None
        self._values: dict[object, T] = {}

    def __set_name__(self, owner: type, name: str) -> None:
        if self._name not in (None, name):
            raise TypeError(f"one Lazy object cannot be both {self._name!r} and {name!r}")
        self._name = name

    @overload
    def __get__(self, instance: None, owner: type) -> Self: ...
    @overload
    def __get__(self, instance: object, owner: type) -> T: ...
    def __get__(self, instance: object | None, owner: type) -> Self | T:
        if instance is None:
            return self
        assert self._name is not None
        if instance not in self._values:
            self._values[instance] = self._compute(instance)
        return self._values[instance]

    def __set__(self, instance: object, value: T) -> None:
        self._values[instance] = value

    def __delete__(self, instance: object) -> None:
        del self._values[instance]


@dataclass(frozen=True)
class Condition:
    """A test on the fields of a model, such as User.age > 30."""

    text: str
    values: tuple[object, ...]
    test: Callable[[Any], bool]

    def matches(self, obj: object) -> bool:
        return self.test(obj)

    def sql(self) -> tuple[str, list[object]]:
        return self.text, list(self.values)

    def __and__(self, other: "Condition") -> "Condition":
        return Condition(
            f"({self.text} AND {other.text})",
            self.values + other.values,
            lambda obj: self.test(obj) and other.test(obj),
        )

    def __or__(self, other: "Condition") -> "Condition":
        return Condition(
            f"({self.text} OR {other.text})",
            self.values + other.values,
            lambda obj: self.test(obj) or other.test(obj),
        )

    def __invert__(self) -> "Condition":
        return Condition(f"(NOT {self.text})", self.values, lambda obj: not self.test(obj))

    def __bool__(self) -> bool:
        raise TypeError("a condition has no truth value; combine conditions with &, | and ~")


class Field[T]:
    """An attribute that accepts only values of one type."""

    def __init__(self, kind: type[T], *, check: Callable[[T], bool] | None = None) -> None:
        self._kind = kind
        self._check = check
        self._name = self._label = "field"

    def __set_name__(self, owner: type, name: str) -> None:
        self._name, self._label = name, f"{owner.__name__}.{name}"

    @overload
    def __get__(self, instance: None, owner: type) -> Self: ...
    @overload
    def __get__(self, instance: object, owner: type) -> T: ...
    def __get__(self, instance: object | None, owner: type) -> Self | T:
        if instance is None:
            return self
        try:
            value: T = instance.__dict__[self._name]
        except KeyError:
            raise AttributeError(f"{self._label} is not set") from None
        return value

    def __set__(self, instance: object, value: T) -> None:
        self._require_type(value)
        if self._check is not None and not self._check(value):
            raise ValueError(f"{self._label} does not accept {value!r}")
        instance.__dict__[self._name] = value

    def __delete__(self, instance: object) -> None:
        try:
            del instance.__dict__[self._name]
        except KeyError:
            raise AttributeError(f"{self._label} is not set") from None

    def _require_type(self, value: object) -> None:
        if type(value) is not self._kind:
            expected, found = self._kind.__name__, type(value).__name__
            raise TypeError(f"{self._label} must be {expected}, not {found}")

    def _compare(self, symbol: str, test: Callable[[Any, Any], bool], value: T) -> Condition:
        self._require_type(value)
        return Condition(
            f"{self._name} {symbol} ?",
            (value,),
            lambda obj: test(self.__get__(obj, type(obj)), value),
        )

    __hash__ = object.__hash__

    def __eq__(self, value: T) -> Condition:  # type: ignore[override]
        return self._compare("=", operator.eq, value)

    def __ne__(self, value: T) -> Condition:  # type: ignore[override]
        return self._compare("!=", operator.ne, value)

    def __lt__(self, value: T) -> Condition:
        return self._compare("<", operator.lt, value)

    def __le__(self, value: T) -> Condition:
        return self._compare("<=", operator.le, value)

    def __gt__(self, value: T) -> Condition:
        return self._compare(">", operator.gt, value)

    def __ge__(self, value: T) -> Condition:
        return self._compare(">=", operator.ge, value)


class Model:
    """Base class for objects with fields."""

    def __init__(self, **values: Any) -> None:
        if unknown := values.keys() - set(self.fields()):
            raise TypeError(f"{type(self).__name__} has no field {', '.join(sorted(unknown))}")
        for name, value in values.items():
            setattr(self, name, value)

    @classmethod
    def fields(cls) -> list[str]:
        names: dict[str, None] = {}
        for base in reversed(cls.__mro__):
            names |= {name: None for name, item in vars(base).items() if isinstance(item, Field)}
        return list(names)
