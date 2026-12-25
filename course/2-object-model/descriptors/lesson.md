# Descriptors

After this unit you can write an attribute with behavior of its own, use it in many classes, and say why it is better than a property there, or why it is not.

You need [attribute-lookup](../attribute-lookup/) first. Statements describe the language unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version or on CPython; CI tests it on every version.

## The model

A descriptor is an object that lives in a class and answers for an attribute. When you read `user.age`, Python finds the object in the class, sees that its type has `__get__`, and calls it:

| You write | Python calls |
|---|---|
| `user.age` | `descriptor.__get__(user, User)` |
| `User.age` | `descriptor.__get__(None, User)` |
| `user.age = 36` | `descriptor.__set__(user, 36)` |
| `del user.age` | `descriptor.__delete__(user)` |
| `class User: age = descriptor` | `descriptor.__set_name__(User, "age")` |

You use descriptors all the time. Functions are descriptors: `__get__` turns them into bound methods. `property`, `classmethod` and `staticmethod` are descriptors. So are the fields of most ORMs and the attributes that `__slots__` creates.

The most important fact is about numbers: **there is one descriptor object per class attribute, and it serves every instance.** So a descriptor has two kinds of data:

- **About the attribute:** its name, its type, its rules. That belongs in the descriptor.
- **About one instance:** its value. That belongs in the instance.

Almost every bug with descriptors is data of the second kind in the first place.

```python verified
class Percentage:
    """A number from 0 to 100. Reusable: the rule is here, the values are in the instances."""

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    def __get__(self, instance: object, owner: type) -> object:
        if instance is None:
            return self
        return instance.__dict__[self.name]

    def __set__(self, instance: object, value: float) -> None:
        if not 0 <= value <= 100:
            raise ValueError(f"{self.name} must be from 0 to 100, not {value}")
        instance.__dict__[self.name] = value

class Battery:
    charge = Percentage()
    health = Percentage()

one, two = Battery(), Battery()
one.charge, one.health, two.charge = 80, 95, 10
assert (one.charge, one.health, two.charge) == (80, 95, 10)
try:
    one.charge = 120
except ValueError as error:
    assert str(error) == "charge must be from 0 to 100, not 120"
assert one.charge == 80
```

With properties, you would write the check twice in this class and again in the next one. That is the case for a descriptor: **the same behavior for several attributes or classes.**

## Where the model stops

**Storing under the same name works only with `__set__`.** `Percentage` uses `instance.__dict__["charge"]` although the attribute has the same name. That is safe because a descriptor with `__set__` is a data descriptor and is asked first. Without `__set__`, the entry hides the descriptor from then on. That can be a bug, or exactly what you want: compute once, store under your own name, step aside.

**No `__dict__`, no storage.** An instance with `__slots__` has no dictionary, so this pattern fails there. `functools.cached_property` does, too.

**`__set_name__` runs only in the class statement.** If you add a descriptor to a finished class with `User.age = Field()`, nobody calls it. The same object under two names gets two calls, and the second one overwrites what the first one stored.

**Computing once is not the same as computing once per thread.** `functools.cached_property` is the standard tool for lazy attributes. Since 3.12 it has no lock, so two threads that read the attribute at the same moment can both compute it [claim:functools.cached-property.no-lock]. If the computation is only slow, that costs time. If it opens a connection or counts something, you have two of them. Then take a lock yourself, around the check and the computation.

## Worked examples

### Fails: one value for everybody

```python verified
class Remembered:
    def __init__(self, default: object) -> None:
        self.value = default

    def __get__(self, instance: object, owner: type) -> object:
        return self.value

    def __set__(self, instance: object, value: object) -> None:
        self.value = value

class Window:
    title = Remembered("untitled")

first, second = Window(), Window()
first.title = "report"
assert second.title == "report"  # the wrong window has the new title
assert Window().title == "report"  # and so has every window that is created later
```

With a single window the class works, and so do its tests. `self` in a descriptor is the descriptor, not the window. A test for a descriptor needs at least **two instances and two attributes**.

A tempting repair is a dictionary in the descriptor, with the instance as the key. It fixes the wrong title and brings three new problems. The dictionary keeps every instance alive. It cannot take instances without a hash. And it compares by equality, so two equal instances share an entry. Using `id(instance)` as the key avoids those and is worse: when an object is gone, the next one can get the same `id`, and with it the old value.

### Answers on the class

What should `User.age` return? For most descriptors: the descriptor itself, so that tools and people can look at it. That is why nearly every `__get__` starts with `if instance is None: return self`.

Some libraries do more. There the class attribute stands for "this column", and its operators build a description instead of computing something:

```python verified
class Path:
    """Builds a path such as user/address/city, instead of reading anything."""

    def __init__(self, *parts: str) -> None:
        self.parts = parts

    def __truediv__(self, part: str) -> "Path":
        return Path(*self.parts, part)

    def __str__(self) -> str:
        return "/".join(self.parts)

class Schema:
    user = Path("user")

assert str(Schema.user / "address" / "city") == "user/address/city"
```

ORMs use this for `User.age > 30` (ecosystem). It reads well, and it has two traps. The first is `==`. A class that defines `__eq__` gets `__hash__ = None` unless it defines `__hash__` as well, so its objects cannot be keys any more. And everything that compares, such as `item in some_list`, gets your description where it expects a truth value.

The second trap is `and`. Python does not let you change `and`, `or` and `not`. It asks the left side for its truth value and then returns one of the two sides. An object without a `__bool__` is true, so `a and b` silently returns `b`:

```python verified
class Rule:
    def __init__(self, text: str) -> None:
        self.text = text

both = Rule("age > 30") and Rule("name = 'ada'")
assert both.text == "name = 'ada'"  # half of the condition is gone, without an error
```

Libraries use `&`, `|` and `~` for that reason, and make `bool()` raise an error. Note that `&` binds more tightly than `>`: `User.age > 30 & ...` needs parentheses around each comparison.

### Whose job is it?

A descriptor hears about assignments. It does not hear about anything else:

```python verified
heard: list[str] = []

class Watched:
    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    def __get__(self, instance: object, owner: type) -> object:
        return instance.__dict__[self.name]

    def __set__(self, instance: object, value: object) -> None:
        heard.append(self.name)
        instance.__dict__[self.name] = value

class Basket:
    items = Watched()

basket = Basket()
basket.items = ["apple"]
basket.items.append("pear")   # reads the attribute, then changes the list
assert heard == ["items"]
basket.items += ["plum"]      # reads, changes the list, and assigns it again
assert heard == ["items", "items"]
```

`append` changed the basket, and the descriptor does not know. If you need to know about changes *inside* values, comparing two states is more honest than listening at the door.

## Edge cases

- **Exact types.** `isinstance(True, int)` is true, because `bool` is a subclass of `int`. If `True` is not a valid age, compare `type(value) is int`.
- **Check first, store second.** If a check fails after storing, the object keeps a value that it should have refused.
- **Not set is not `None`.** Raise `AttributeError` for a missing value. `hasattr` and `getattr(obj, name, default)` depend on it.
- **`None` as a result.** A cache that tests `if value is None` computes such values again and again. Ask whether the key is there.
- **Copies.** `copy.copy(obj)` makes a new instance dictionary with the *same* values in it. Whatever you store in an instance and later change in place is shared with its copies. Replace it instead.
- **Inheritance.** A descriptor in a base class serves the subclasses, too. If the subclass defines the name again, `vars()` of each class shows only its own part. Go through the MRO to find them all.
- **Lifetimes.** Data in the class lives as long as the class. To check that you do not keep instances alive, hold a `weakref.ref`, delete the instance, run `gc.collect()`, and see whether the reference is dead. Keep the class alive in that test, or everything disappears together and the test passes for the wrong reason.

## When not to use it

- **One attribute in one class:** use `property`. Everybody can read it.
- **A lazy attribute:** use `functools.cached_property`. Building your own is a good exercise and rarely a good idea.
- **Classes that only carry data:** use `dataclasses`, and check values in `__post_init__`. For data from outside, use a validation library (ecosystem).
- **Several fields that must fit together:** a descriptor sees one field at a time. Check the whole in a method.
- **To hide work:** `obj.name` looks cheap. If reading it sends a request, make it a method.

## Sources

- [Descriptor guide](https://docs.python.org/3/howto/descriptor.html) by Raymond Hettinger, with pure Python versions of `property` and bound methods
- [Implementing descriptors](https://docs.python.org/3/reference/datamodel.html#implementing-descriptors)
- [functools.cached_property](https://docs.python.org/3/library/functools.html#functools.cached_property)
- [SQLAlchemy: operators](https://docs.sqlalchemy.org/en/20/core/operators.html), a large example of the mapper in this unit
