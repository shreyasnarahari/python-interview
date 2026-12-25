# Operators and containers

After this unit you can write a type that works with `+`, `<`, `in`, `len()`, slices, sets and `match` as naturally as the built-in types do.

Statements describe the language unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

An operator is a question to two objects. For `a + b`, Python asks `a` first: `a.__add__(b)`. If `a` answers `NotImplemented`, Python asks `b`: `b.__radd__(a)`. If `b` does not know either, Python raises `TypeError`.

`NotImplemented` is a value that you *return*. It means "I don't know, ask the other one". Do not confuse it with `NotImplementedError`, an exception for unfinished code. **Returning `False` or raising `TypeError` is an answer, and ends the search.** So a type should say `NotImplemented` for everything it does not know.

| You write | First question | Second question | Nobody knows |
|---|---|---|---|
| `a + b` | `a.__add__(b)` | `b.__radd__(a)` | `TypeError` |
| `a < b` | `a.__lt__(b)` | `b.__gt__(a)` | `TypeError` |
| `a == b` | `a.__eq__(b)` | `b.__eq__(a)` | `a is b` |
| `a += b` | `a.__iadd__(b)` | then as `a = a + b` | `TypeError` |

There is one exception to the order: if `type(b)` is a subclass of `type(a)` and has its own version of the method, `b` is asked first. A special case may know better than the general one.

Containers work the same way. `len(x)` calls `__len__`, `x[i]` calls `__getitem__`, `v in x` calls `__contains__`, and `for v in x` calls `__iter__`. You rarely need to write all of them. If you inherit from `collections.abc.Sequence` and write `__len__` and `__getitem__`, you get iteration, `in`, `reversed()`, `index()` and `count()` (library).

```python verified
class Meters:
    def __init__(self, value: float) -> None:
        self.value = value

    def __add__(self, other: object) -> "Meters":
        if isinstance(other, Meters):
            return Meters(self.value + other.value)
        return NotImplemented

class Feet:
    def __init__(self, value: float) -> None:
        self.value = value

    def __radd__(self, other: object) -> Meters:
        if isinstance(other, Meters):
            return Meters(other.value + self.value * 0.3048)
        return NotImplemented

total = Meters(1) + Feet(10)  # Meters has never heard of Feet
assert round(total.value, 3) == 4.048
try:
    Meters(1) + 1
except TypeError as error:
    assert "unsupported operand" in str(error)
```

Because `Meters` said "I don't know", a type that was written later could join in.

## Where the model stops

**`==` never fails.** If nobody knows an answer, Python compares identity. A wrong `__eq__` therefore shows up as a silent `False`, not as an error.

**`==` and `hash()` belong together.** A set files an object under its hash and then compares with `==`. That works only if equal objects have equal hashes, and if neither changes while the object is in the set. Python cannot check that for you. It does one thing: a class that defines `__eq__` but not `__hash__` gets `__hash__ = None`, so its objects cannot be keys.

**Not every order is total.** For numbers, exactly one of `a < b`, `a == b` and `a > b` is true. For sets, `{1} <= {2}` and `{2} <= {1}` are both false. `functools.total_ordering` builds the missing methods from one that you write, and it assumes a total order (library). For anything else, write all four yourself.

**`and`, `or` and `not` cannot be changed.** They use the truth value: `__bool__`, or else `__len__`, or else true.

## Worked examples

### Fails: an answer that nobody asked for

```python verified
from unittest.mock import ANY

class Version:
    def __init__(self, *parts: int) -> None:
        self.parts = parts

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return False  # looks careful
        return self.parts == other.parts

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return False
        return self.parts < other.parts

assert ANY == Version(1, 2)
assert not Version(1, 2) == ANY  # the same question, another answer

in_order = sorted(["1.0", Version(1), Version(2)])
assert [getattr(item, "parts", item) for item in in_order] == ["1.0", (1,), (2,)]
try:
    sorted([Version(1), Version(2), "1.0"])
except TypeError as error:
    assert "'<' not supported" in str(error)
```

`mock.ANY` wants to be equal to everything. In the first line it is asked first, and says yes. In the second line `Version` is asked first, says a definite no, and `ANY` never gets a word in. Equality has become one-sided.

The lists are worse. A string got into both of them by mistake. In the first one, only `Version` objects are asked whether they are smaller than the string. They claim to know, so `sorted` returns something that looks fine, and the mistake travels on. In the second one, the string happens to be asked, does not know, and Python raises the error that you want in both cases.

Two changes repair it: return `NotImplemented` in both places. Then `Version(1, 2) == ANY` is true, `Version(1) == "1.0"` is still `False`, and sorting either list raises `TypeError`.

### Slices

`x[1:3]` calls `x.__getitem__(slice(1, 3, None))`. The same method gets an integer or a slice, and you decide by type. A `slice` object can turn missing and negative limits into real positions for a given length:

```python verified
assert slice(None, -1).indices(5) == (0, 4, 1)
assert slice(-2, None).indices(5) == (3, 5, 1)
assert slice(3, 99).indices(5) == (3, 5, 1)

class Steps:
    """The numbers 0, 10, 20 and so on."""

    def __init__(self, count: int) -> None:
        self.count = count

    def __len__(self) -> int:
        return self.count

    def __getitem__(self, index: int | slice) -> object:
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(self.count))]
        if index < 0:
            index += self.count
        if not 0 <= index < self.count:
            raise IndexError("no such step")
        return index * 10

steps = Steps(5)
assert steps[-1] == 40
assert steps[1:-1] == [10, 20, 30]
assert list(steps) == [0, 10, 20, 30, 40]
```

Two things to notice. First, `list(steps)` works although there is no `__iter__`: Python falls back to `__getitem__` with 0, 1, 2 and so on until `IndexError`. If you forget to raise `IndexError`, such a loop never ends. Second, this slice is a plain list. For `list`, `str`, `tuple` and `range`, a slice has the same type as the whole, and users expect that of your type, too.

Often you need no arithmetic at all. If your object wraps a tuple, a list or a `range`, pass the slice on to it, and wrap the result.

### Taking objects apart

In `case Point(x, y)`, Python first checks `isinstance`. Then it needs to know which attributes the positions mean. `__match_args__` says so. Dataclasses set it for you (library).

```python verified
class Point:
    __match_args__ = ("x", "y")

    def __init__(self, x: int, y: int) -> None:
        self.x, self.y = x, y

def describe(value: object) -> str:
    match value:
        case Point(0, 0):
            return "origin"
        case Point(x, y) if x == y:
            return f"on the diagonal at {x}"
        case Point(x=x):
            return f"at x = {x}"
        case [Point(), *others]:
            return f"a point and {len(others)} more things"
        case {"kind": str(kind), **rest} if not rest:
            return f"only a kind: {kind}"
        case _:
            return "something else"

assert describe(Point(0, 0)) == "origin"
assert describe(Point(3, 3)) == "on the diagonal at 3"
assert describe(Point(1, 2)) == "at x = 1"
assert describe([Point(1, 2), "a", "b"]) == "a point and 2 more things"
assert describe({"kind": "box"}) == "only a kind: box"
assert describe({"kind": "box", "size": 3}) == "something else"
assert describe("ab") == "something else"
```

- A bare name such as `x` always matches and binds. To compare with a constant, use a literal or a dotted name such as `Color.RED`.
- A sequence pattern matches lists, tuples and other `Sequence` types, but never `str` or `bytes`.
- A mapping pattern ignores extra keys. Capture them with `**rest` if they matter.
- A guard runs after the names have been bound. If it is false, the next case is tried.

### Values that never change

Objects that are equal and used as keys should not change. For such objects, "changing" means making a changed copy. From 3.13, `copy.replace(obj, name=value)` does that for any type with a `__replace__` method [claim:copy.replace.exists], and dataclasses have one [claim:dataclasses.replace-method]. Before that, use `dataclasses.replace` for dataclasses, or call your own method.

```python verified
import copy
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Room:
    name: str
    seats: int

room = Room("A1", 20)
larger = replace(room, seats=30)
assert (room.seats, larger.seats) == (20, 30)
if hasattr(copy, "replace"):
    assert copy.replace(room, seats=30) == larger
```

## Edge cases

- **`sum()` starts with 0**, so the first step is `0 + item`. Your type needs `__radd__` for that, or callers must pass a start value.
- **`bool` is an `int`.** `price * True` works unless you check with `type(factor) is int`.
- **`a - b` needs `__rsub__` with the order reversed.** Do not reuse `__sub__`; only `+` and `*` do not care about the order, and not for all types.
- **`+=` changes a list in place** but gives a new tuple. Without `__iadd__`, `a += b` binds `a` to a new object, and other names still refer to the old one.
- **`NotImplemented` in an `if`** is a mistake. It used to count as true; from 3.14 it raises `TypeError` [claim:python.notimplemented.truth-value]. This happens in code such as `return not self.__eq__(other)`. Write `not self == other`.
- **Equal in more than one way.** If `==` ignores upper and lower case, `hash()` must do so, too. Derive both from the same key.
- **Different descriptions of the same value.** If two descriptions mean the same thing, make them equal, and give them equal hashes.
- **Huge ranges.** A type that describes many items should not loop over them to answer `in` or `len()`. `range` computes the answer, and can do a lot of work for you.

## When not to use it

- **When the meaning is not obvious.** `user + group` needs an explanation, and `group.add(user)` does not. Operators are for things that behave like numbers, sets or sequences.
- **For a record with fields:** `@dataclass` writes `__eq__`, `__repr__` and `__match_args__`. With `order=True` it compares fields from left to right, which is right only if that is what "less" means for you.
- **To accept everything:** converting strings or tuples inside `__eq__` looks friendly, and breaks the hash rule and symmetry.
- **`match` for one simple question:** `if` is shorter. For behavior that depends on the type, a method is often better.

## Sources

- [Emulating numeric types](https://docs.python.org/3/reference/datamodel.html#emulating-numeric-types) and [emulating container types](https://docs.python.org/3/reference/datamodel.html#emulating-container-types)
- [`object.__hash__`](https://docs.python.org/3/reference/datamodel.html#object.__hash__)
- [collections.abc](https://docs.python.org/3/library/collections.abc.html), with the table of methods you get for free
- [PEP 634](https://peps.python.org/pep-0634/) (rules of `match`) and [PEP 636](https://peps.python.org/pep-0636/) (tutorial)
- [copy.replace](https://docs.python.org/3/library/copy.html#copy.replace)
