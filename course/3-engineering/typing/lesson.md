# Typing

After this unit you can describe an API so precisely that a type checker finds wrong calls, and you can tell where the checker believes you instead of checking.

Statements about checkers describe `mypy` in strict mode (ecosystem). Other checkers agree on the rules, but not always on the messages. Statements about run time describe the language and the standard library. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version. CI also runs `mypy --strict` on the examples: a line with `# type: ignore[...]` is one that the checker must reject.

## The model

There are two programs. **Python runs your code and ignores annotations. The checker reads your code and never runs it.** The checker knows only what the source says, and Python does not care what the checker thinks. So a type is not a check of the data. It is a claim about the code, and the checker tests whether all claims fit together.

The most useful claim is a *connection*. "Takes a list, returns something" says little. "Returns one of the things that are in the list" says what a caller wants to know. A **type variable** expresses this: the same letter means the same type.

```python verified
def longest[T: (str, bytes)](items: list[T]) -> T:
    return max(items, key=len)

name = longest(["ada", "grace"])
assert name.upper() == "GRACE"      # the checker knows that this is a str
data = longest([b"a", b"bc"])
assert data.hex() == "6263"         # and that this is bytes
```

**`Any` switches the checker off** for everything it touches. A value of type `Any` can be used as anything, and the result of that is `Any` again. **`object` is the opposite**: every value is an object, but you can do almost nothing with it until you have asked what it is. When you do not know a type, `object` is the honest answer.

## Where the model stops

**A claim is not a check.** `cast(int, value)` returns `value` as it is. It only tells the checker to believe you. The same is true for a wrong annotation at the edge of your program, where the data comes from a file or the network. There, look at the data at run time.

**`isinstance` sees less than a type says.** The checker distinguishes `list[int]` and `list[str]`; at run time both are `list`.

**A protocol with `isinstance` checks names only.** With `@runtime_checkable`, `isinstance(x, SupportsClose)` asks whether there is an attribute `close`. It does not look at the parameters (library).

## Worked examples

### Fails: a cast that hides a bug

```python verified
import json
from typing import TypedDict, cast

class Event(TypedDict):
    name: str
    attempt: int

def parse_trusting(text: str) -> Event:
    return cast(Event, json.loads(text))

event = parse_trusting('{"name": "login", "attempt": "3"}')
try:
    print(event["attempt"] + 1)
except TypeError as error:
    assert "concatenate" in str(error)
else:
    raise AssertionError("the bug should have shown up")
```

The checker is satisfied: the function promises an `Event`, and `attempt` is an `int`. The data disagrees, and the error appears far away from the function that is wrong. A `TypedDict` describes the keys of an ordinary `dict`. Nobody compares it with the real one.

At the edge of the program, start from `object` and earn the type:

```python verified
import json
from dataclasses import dataclass

@dataclass(frozen=True)
class Event:
    name: str
    attempt: int

def parse(text: str) -> Event:
    data: object = json.loads(text)
    match data:
        case {"name": str(name), "attempt": int(attempt)} if not isinstance(attempt, bool):
            return Event(name, attempt)
    raise ValueError("expected an event with a name and an attempt")

assert parse('{"name": "login", "attempt": 3}') == Event("login", 3)
for wrong in ('{"name": "login", "attempt": "3"}', "[]", '{"attempt": true, "name": "x"}'):
    try:
        parse(wrong)
    except ValueError:
        continue
    raise AssertionError(f"accepted {wrong}")
```

There is no `cast` here, and no `Any` either after the first line. The checker follows the `match` and knows what `name` and `attempt` are.

### What fits where

A `Dog` fits where an `Animal` is expected. What about a *list* of dogs, or a *function* that takes dogs? That is **variance**, and you can work it out by asking who puts what in.

```python verified
from collections.abc import Callable, Sequence

class Animal:
    name = "animal"

class Dog(Animal):
    name = "dog"

def names(animals: Sequence[Animal]) -> list[str]:
    return [animal.name for animal in animals]

def add_animal(animals: list[Animal]) -> None:
    animals.append(Animal())

def with_dog(use: Callable[[Dog], str]) -> str:
    return use(Dog())

def pet(animal: Animal) -> str:
    return f"petting a {animal.name}"

dogs: list[Dog] = [Dog()]
assert names(dogs) == ["dog"]           # reading only: fine
add_animal(dogs)  # type: ignore[arg-type]
assert dogs[1].name == "animal"         # that is why: now there is an animal among the dogs
assert with_dog(pet) == "petting a dog"  # who can pet any animal can pet a dog
```

- **Only read** (covariant): `Sequence[Dog]` fits `Sequence[Animal]`.
- **Only passed in** (contravariant): a function for any `Animal` fits where a function for `Dog` is expected, and not the other way round.
- **Both** (invariant): `list[Dog]` does not fit `list[Animal]`.

So a parameter that you only read should be a `Sequence` or an `Iterable`, not a `list`. With the syntax `class Box[T]`, the checker works out the variance from how the class uses `T`.

### Describing behavior instead of ancestry

A `Protocol` says what an object must be able to do. A class fits without inheriting anything, even if it is older than the protocol.

```python verified
from typing import Protocol

class Store[K, V](Protocol):
    def read(self, key: K, /) -> V: ...

class Squares:
    def read(self, key: int, /) -> int:
        return key * key

def read_twice[K, V](store: Store[K, V], key: K) -> tuple[V, V]:
    return store.read(key), store.read(key)

pair = read_twice(Squares(), 3)
assert pair[0] + pair[1] == 18
try:
    read_twice("abc", 3)  # type: ignore[arg-type]
except AttributeError:
    pass
```

The `/` makes the parameter positional. Without it, its *name* would be part of the promise, and a class that calls it `index` would not fit.

### When the result depends on the argument

`dict.get(key)` can return `None`, and `dict.get(key, 0)` cannot. One signature cannot say that. `@overload` lists several. Only the last definition, without `@overload`, is real code; callers see only the others.

```python verified
from typing import assert_type, overload

@overload
def first(items: list[int]) -> int | None: ...
@overload
def first[D](items: list[int], default: D) -> int | D: ...
def first(items: list[int], default: object = None) -> object:
    return items[0] if items else default

assert_type(first([1]), int | None)
assert_type(first([1], 0), int)
assert_type(first([], "none"), int | str)
assert (first([1]), first([], 0), first([])) == (1, 0, None)
```

The checker takes the first overload that fits, so put the more specific one first. It checks the real code only loosely against the overloads: `object` was accepted here. Test it.

### Telling the checker what you found out

After `if isinstance(x, str)`, the checker treats `x` as a `str` in that branch. This is **narrowing**. If you put the question into a function of your own, the result is only a `bool`, and the knowledge is lost. `TypeIs[...]` as the return type keeps it, in *both* branches:

```python verified
import sys

if sys.version_info >= (3, 13):
    from typing import TypeIs
else:
    from typing_extensions import TypeIs

def is_text(value: str | bytes) -> TypeIs[str]:
    return isinstance(value, str)

def to_bytes(value: str | bytes) -> bytes:
    if is_text(value):
        return value.encode()
    return value  # the checker knows that this is bytes

assert to_bytes("a") == to_bytes(b"a") == b"a"
```

`TypeIs` is in `typing` from 3.13 [claim:typing.typeis]. Before that, it comes from the package `typing_extensions`. The older `TypeGuard` narrows only the branch in which the answer was yes. Both are promises that the checker does not verify: a wrong `return` makes everything after it wrong.

### Decorators

A decorator takes a function and returns a function. `Callable[..., R]` keeps the result type and forgets the parameters. A **parameter specification**, `**P`, stands for all of them. `Concatenate` describes a decorator that adds or removes one:

```python verified
from collections.abc import Callable
from functools import wraps
from typing import Concatenate

class Session:
    def __init__(self) -> None:
        self.queries: list[str] = []

def with_session[**P, R](function: Callable[Concatenate[Session, P], R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return function(Session(), *args, **kwargs)
    return wrapper

@with_session
def count_rows(session: Session, table: str, *, limit: int = 10) -> str:
    session.queries.append(table)
    return f"{table}: {len(session.queries)} query, limit {limit}"

assert count_rows("users", limit=5) == "users: 1 query, limit 5"
assert count_rows("users", limit="5").endswith("5")  # type: ignore[arg-type]
```

The caller sees a function without `session`. `wraps` does something else: it copies the name and the docstring at run time. You need both.

## Edge cases

- **Different types in one container.** A dictionary from names to values of many types is a `dict[str, object]`. To get a type back, ask with `isinstance`. If the caller hands you the class, `type[T]` connects it with the result: after `isinstance(value, kind)`, the value is a `T`.
- **`None` as a default** means "nothing" only if `None` is not a valid value. Otherwise use a private class for the marker, so that `isinstance(default, _Missing)` can narrow it.
- **`bool` is an `int`**, for the checker as well. `True` fits an `int` parameter.
- **A lambda** gets its parameter types from the place where it is used. If the checker cannot infer them, write a named function.
- **New syntax and old versions.** `def f[T](...)` works from 3.12, but defaults for type variables, `def f[T = int]`, only from 3.13 [claim:typing.type-parameter-defaults]. Before that they are a syntax error.
- **`ReadOnly`** for keys of a `TypedDict` exists from 3.13 [claim:typing.readonly]. It allows passing a dictionary with a more specific value type.
- **To see what the checker thinks**, write `reveal_type(x)`. To pin it down in a test, use `assert_type(x, int)`.
- **Unused ignore comments.** Strict mode reports a `# type: ignore` that hides nothing. That makes it a tool for testing that a wrong call is rejected.

## When not to use it

- **For data from outside:** types do not validate. Check at run time, once, at the edge.
- **When the type is longer than the code:** three nested type variables to avoid one `object` do not help the reader. Simplify the API first.
- **`cast`:** only where you know something that the checker cannot know, with a comment that says what. An `assert isinstance(...)` is almost always better, because it fails when you are wrong.
- **`Any`:** only next to a library without types, and wrap that place in a function with real types.
- **For a script of thirty lines** that you run once.

## Sources

- [typing](https://docs.python.org/3/library/typing.html) and [the typing specification](https://typing.python.org/en/latest/spec/)
- [Generics and variance](https://typing.python.org/en/latest/spec/generics.html), [narrowing](https://typing.python.org/en/latest/spec/narrowing.html), [overloads](https://typing.python.org/en/latest/spec/overload.html)
- [mypy: common issues](https://mypy.readthedocs.io/en/stable/common_issues.html)
- [PEP 695](https://peps.python.org/pep-0695/) (syntax), [PEP 612](https://peps.python.org/pep-0612/) (`ParamSpec`), [PEP 742](https://peps.python.org/pep-0742/) (`TypeIs`)
