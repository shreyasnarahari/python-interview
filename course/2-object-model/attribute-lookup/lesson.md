# Attribute lookup

After this unit you can predict the result of any `obj.name`: which place it comes from, and why another place did not win.

Almost everything here is guaranteed by the language. CPython details are marked, and an ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

`obj.name` is a search. There are three kinds of places to look:

1. **The type of `obj`**, and the classes it inherits from. They are searched in one fixed order, the *method resolution order* (MRO). `type(obj).__mro__` shows it. The first class that has the name in its own `__dict__` decides; the others are not asked.
2. **The instance dictionary**, `obj.__dict__`. It holds what `self.x = ...` stored.
3. **`__getattr__`**, a method that some classes have. It is called only if the search has failed, and can make up an answer.

If only plain values were involved, the rule would be "instance first, then class". But some attributes *do* something when they are read. A function in a class becomes a bound method. A property calls your code. Such an attribute is a **descriptor**: an object whose *type* has a method `__get__`, `__set__` or `__delete__`.

Descriptors come in two strengths:

- **A data descriptor** has `__set__` or `__delete__`. It wants to control writing, so it must not be hidden by an entry in the instance dictionary. It wins over the instance. Properties are data descriptors, even without a setter.
- **A non-data descriptor** has only `__get__`. The instance dictionary wins over it. Functions are non-data descriptors.

So the complete order for an instance is:

| Step | Where | Example |
|---|---|---|
| 1 | data descriptor from the class | a property |
| 2 | instance dictionary | `self.x = 1` |
| 3 | other descriptor, or plain value, from the class | a method, a class constant |
| 4 | `__getattr__` from the class | a proxy |
| 5 | `AttributeError` | |

A descriptor is not returned as it is. Python calls `__get__(instance, owner)` on it and returns the result.

```python verified
class Celsius:
    unit = "C"

    def __init__(self) -> None:
        self.degrees = 20

    @property
    def text(self) -> str:
        return f"{self.degrees} {self.unit}"

    def warm(self) -> str:
        return "warm"


reading = Celsius()
vars(reading).update(text="instance", unit="instance", warm="instance")

assert reading.text == "20 instance"  # step 1: the property beats the entry "text"
assert reading.unit == "instance"  # step 2 beats the plain value in the class
assert reading.warm == "instance"  # step 2 beats the function in the class
```

## Where the model stops

**Special methods skip the instance.** `len(obj)` does not look up `obj.__len__`. It goes to the type directly, because the operation belongs to the type and must be fast. An entry in the instance dictionary is ignored:

```python verified
class Box:
    def __len__(self) -> int:
        return 3


box = Box()
box.__len__ = lambda: 5
assert box.__len__() == 5  # ordinary lookup
assert len(box) == 3  # special method lookup
```

The same holds for the descriptor methods themselves. An object with a `__get__` in its *own* dictionary is not a descriptor.

**A class is an object, too.** `User.name` searches the class and its bases, and also the type of the class, its metaclass. The order is related but not the same; the gate asks you to find it.

**`__getattr__` can hide a bug.** It also runs if a property raises `AttributeError` by mistake. The next section shows it.

**`__getattribute__` replaces everything.** A class that defines it takes over the whole search. You almost never want that. Do not confuse it with `__getattr__`, which only fills gaps.

**Not every object has a dictionary.** With `__slots__`, the values live in fixed places, and the class has a data descriptor for each of them. Step 2 is missing then, but the others stay.

## Worked examples

### Fails: the property that is "missing"

```python verified
class Order:
    def __init__(self, options: dict[str, str]) -> None:
        self.options = options

    @property
    def total(self) -> float:
        return self.price * 2  # typo: there is no attribute "price"

    def __getattr__(self, name: str) -> str:
        try:
            return self.options[name]
        except KeyError:
            raise AttributeError(f"no option {name!r}") from None


order = Order({"color": "red"})
assert order.color == "red"
try:
    _ = order.total
except AttributeError as error:
    message = str(error)
assert message == "no option 'total'"
```

`total` exists. The message says that it does not. Here is what happened: the property ran and failed on `self.price`. An `AttributeError` that comes out of `__get__` means "not here" to the search, so Python went on to `__getattr__("total")`. That failed as well, and its error is the one you see.

If you ever hunt an error like this one, call the property's function directly: `type(order).total.fget(order)` shows the original error. To avoid the problem, let properties raise something other than `AttributeError`.

### Writing is not searching

Reading searches many places. Writing does not. `obj.name = value` goes to a data descriptor of the class if there is one. Otherwise it writes to the instance dictionary, whatever the class has:

```python verified
class Page:
    views = 0
    tags: list[str] = []


first, second = Page(), Page()
first.views += 1  # reads the class value 0, writes 1 to the instance
first.tags.append("new")  # reads the class value, and changes that object

assert (first.views, second.views, Page.views) == (1, 0, 0)
assert second.tags == ["new"]  # one list for all pages
assert vars(first) == {"views": 1}
```

`+=` reads from one place and writes to another. Mutating never writes an attribute at all. That is why a mutable value in the class is shared, and why a counter in the class seems to work until you look at another instance.

### Two parents

With several base classes, the MRO keeps two promises: a class comes before its parents, and parents keep the order in which you listed them.

```python verified
class Base:
    def save(self) -> list[str]:
        return ["base"]


class Audited(Base):
    def save(self) -> list[str]:
        return ["audit", *super().save()]


class Cached(Base):
    def save(self) -> list[str]:
        return ["cache", *super().save()]


class Record(Audited, Cached):
    pass


assert [cls.__name__ for cls in Record.__mro__] == ["Record", "Audited", "Cached", "Base", "object"]
assert Record().save() == ["audit", "cache", "base"]
```

`super()` in `Audited` does not mean "my parent". It means "the next class in the MRO *of this object*", which is `Cached` here, a class that `Audited` has never heard of. If a hierarchy cannot keep both promises, the class statement raises `TypeError`.

### Looking without touching

Sometimes you want to know where an attribute is without running its code. `inspect.getattr_static` searches, but does not call `__get__` or `__getattr__`. `vars(obj)` shows only the instance dictionary, and `vars(cls)` only what is in that one class:

```python verified
import inspect


class Sensor:
    @property
    def value(self) -> float:
        raise ConnectionError("the sensor is offline")


assert isinstance(inspect.getattr_static(Sensor(), "value"), property)
owner = next(cls for cls in Sensor.__mro__ if "value" in vars(cls))
assert owner is Sensor
```

`vars(cls)` may contain names that you did not write. From 3.13, for example, every class has `__static_attributes__`, the names that its methods assign to `self` [claim:python.classes.static-attributes].

## Edge cases

- **A descriptor without `__get__`** can still be a data descriptor. Reading then goes to the instance dictionary, and if the name is not there, returns the descriptor object itself.
- **`__delete__` alone** is enough to make a data descriptor.
- **`None` is a value.** An attribute whose value is `None` has been found. Use a private marker object for "not found", not `None`.
- **`__getattr__` and unfinished objects.** `copy` and `pickle` create an object without calling `__init__`, and then ask it questions. A `__getattr__` that uses an attribute which is not there yet calls itself, until `RecursionError`.
- **`__getattr__` answers for everything.** `hasattr`, `copy`, `pickle`, debuggers and mocks ask for special names to find out what an object can do. Do not say yes by accident.
- **`hasattr(obj, name)` runs the search**, including properties. It returns `False` only for `AttributeError`; other errors come through.

## When not to use it

- **`__getattr__` for a handful of names:** write properties. They show up in `dir()`, in the documentation and in your editor, and type checkers know them.
- **`__getattribute__` for logging or access control:** wrap the object or write a descriptor. It is slow, and every mistake recurses.
- **Class attributes as defaults for mutable values:** set them in `__init__`, or use `dataclasses.field(default_factory=list)`.
- **Deep inheritance to share helpers:** the longer the MRO, the harder this search is to follow. Prefer a function or an attribute that holds a helper object.

## Sources

- [Customizing attribute access](https://docs.python.org/3/reference/datamodel.html#customizing-attribute-access)
- [Special method lookup](https://docs.python.org/3/reference/datamodel.html#special-method-lookup)
- [Descriptor guide](https://docs.python.org/3/howto/descriptor.html), in particular "Invocation from an instance"
- [The Python 2.3 method resolution order](https://docs.python.org/3/howto/mro.html), still valid today
- [inspect.getattr_static](https://docs.python.org/3/library/inspect.html#fetching-attributes-statically)
