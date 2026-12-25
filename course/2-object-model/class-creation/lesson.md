# Class creation

After this unit you can change what a `class` statement does, choose the weakest tool that is strong enough, and read annotations in a way that survives the next Python version.

You need [descriptors](../descriptors/) first. Statements describe the language unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

`class` is a statement that runs. Its body is ordinary code, executed once from top to bottom, and the names it leaves behind become the attributes. Then Python calls the *metaclass*, which is `type` unless you say otherwise, to build the class object. This is the order:

```python verified
seen: list[str] = []

class Meta(type):
    @classmethod
    def __prepare__(cls, name, bases):
        seen.append("1 __prepare__: make the namespace")
        return {}

    def __new__(cls, name, bases, namespace):
        seen.append("3 metaclass: create the class")
        return super().__new__(cls, name, bases, namespace)

class Part:
    def __set_name__(self, owner, name):
        seen.append(f"4 __set_name__: {name}")

class Base:
    def __init_subclass__(cls):
        seen.append(f"5 __init_subclass__: {cls.__name__}")

def decorate(cls):
    seen.append(f"6 decorator: {cls.__name__}")
    return cls

@decorate
class Example(Base, metaclass=Meta):
    seen.append("2 body")
    part = Part()

assert seen == [
    "1 __prepare__: make the namespace",
    "2 body",
    "3 metaclass: create the class",
    "4 __set_name__: part",
    "5 __init_subclass__: Example",
    "6 decorator: Example",
]
```

You can step in at each of these points. The later the point, the weaker the tool, and the easier it is to understand:

| Tool | Acts on | Reaches subclasses? | Use it for |
|---|---|---|---|
| nothing special | | | most classes |
| class decorator | the one class it is written on | no | adding methods, collecting information |
| `__set_name__` | one attribute | with the attribute | descriptors that need their name |
| `__init_subclass__` | every subclass | yes | checking or registering subclasses |
| metaclass | the class before it exists, and the class object itself | yes | special namespaces, `len(cls)`, `cls[...]` |

**Choose the first line that is enough.** Every step down affects more code that did not ask for it. Two different metaclasses cannot even be combined in one class without extra work, while decorators can be stacked.

## Where the model stops

**A decorator gets a finished class.** It can add attributes, but not everything can be added later. `__slots__` must be in the namespace when the class is created. That is why `@dataclass(slots=True)` throws your class away and creates a second one (library). See the failing example.

**A decorator does not do what the class statement does.** If the body defines `__eq__`, the class statement sets `__hash__` to `None`. If you set `cls.__eq__` in a decorator, nobody does that for you, and equal objects have different hashes.

**Class creation is import time.** Whatever these tools do happens when the module is imported. An error there stops the program before it starts. A registry that fills itself is empty until somebody imports the module with the subclasses.

**Annotations are not stored in one place.** Up to 3.13, the class body evaluates each annotation at once and stores the results in `__annotations__`, a dictionary in the class [claim:python.annotations.in-class-dictionary]. The newer versions only prepare a function that evaluates them when somebody asks. `"__annotations__" in vars(cls)` is false then. As a consequence, an annotation can mention a class that does not exist yet [claim:python.annotations.unknown-name].

## Worked examples

### Checking subclasses

```python verified
class Message:
    version: int

    def __init_subclass__(cls, *, version: int, **options: object) -> None:
        super().__init_subclass__(**options)
        if version < 1:
            raise ValueError(f"{cls.__name__}: version must be positive")
        cls.version = version

class Login(Message, version=2):
    pass

assert Login.version == 2
try:
    class Broken(Message, version=0):
        pass
except ValueError as error:
    assert str(error) == "Broken: version must be positive"
assert "Broken" not in globals()
```

The keyword arguments of the class statement arrive in `__init_subclass__`. Take those you know and pass the rest to `super()`, so that other base classes can have theirs, and a misspelled name ends in a `TypeError` from `object`.

The hook runs when the class object exists, but its name is not bound yet. An exception stops the statement, so `Broken` never appears. But whatever your hook has already changed *elsewhere* stays changed. So check everything first, and touch shared state last.

### Fails: the class that exists twice

```python verified
from dataclasses import dataclass

created: list[type] = []

class Plugin:
    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        created.append(cls)

@dataclass(slots=True)
class Resize(Plugin):
    width: int = 100

assert len(created) == 2
assert created[0] is not Resize
assert created[1] is Resize
assert created[0].__name__ == created[1].__name__
```

There is one class statement, but two classes. `dataclass` needed `__slots__` in the namespace, so it copied the namespace, added the slots, and called `type(...)` again. That runs `__init_subclass__` a second time, and without the keyword arguments of the class statement.

A registry that refuses duplicates now refuses a perfectly good class. One that keeps the first entry holds the class that was thrown away, and `isinstance` checks against it fail mysteriously. If your hook stores something under a key, decide what the second visit should do. The second class starts with everything that the first one had in its own `vars()`, so a mark that you leave there tells you which case you are in.

### Reading annotations

There are three questions, and they need different tools:

| Question | Up to 3.13 | From 3.14 |
|---|---|---|
| Which names are annotated? | `inspect.get_annotations(cls)` | `annotationlib.get_annotations(cls, format=Format.FORWARDREF)` |
| What does the annotation say? | text, if it was quoted | the same with `Format.STRING` |
| Which type does it mean? | `typing.get_type_hints(cls)` | the same |

The module `annotationlib` exists from 3.14 [claim:annotationlib.exists]. The first two questions can be answered at any time. The third one *evaluates* names, so ask it as late as possible: not while the class is being created, but when somebody needs the type.

```python verified
from typing import get_type_hints

class Account:
    owner: "Person"
    limit: int = 0

try:
    get_type_hints(Account)
except NameError as error:
    assert "Person" in str(error)  # too early

class Person:
    pass

assert get_type_hints(Account) == {"owner": Person, "limit": int}
```

`get_annotations` returns the annotations of one class. `get_type_hints` merges those of all base classes. Mixing them up is a common bug: a decorator suddenly sees fields that belong to somebody else.

`get_type_hints` also runs `eval` on every string. An annotation is code, so do not do that with classes from a source that you do not trust.

### When a metaclass is the right tool

A metaclass is justified if the requirement is about the class *object*, or about the namespace before the class exists. Here, a duplicate name in the body should be an error. After the body has run, the first value is gone, so no later tool can see it:

```python verified
class NoDuplicates(dict):
    def __setitem__(self, name: str, value: object) -> None:
        if name in self and not name.startswith("__"):
            raise TypeError(f"{name!r} is defined twice")
        super().__setitem__(name, value)

class Strict(type):
    @classmethod
    def __prepare__(cls, name, bases):
        return NoDuplicates()

    def __new__(cls, name, bases, namespace):
        return super().__new__(cls, name, bases, dict(namespace))

try:
    class Tests(metaclass=Strict):
        def test_login(self): ...
        def test_login(self): ...
except TypeError as error:
    assert str(error) == "'test_login' is defined twice"
```

`enum` does something similar. For this particular check, a linter is still the better answer (ecosystem).

## Edge cases

- **`ClassVar`.** An annotation with `ClassVar` says "this is not a field". It can be spelled `ClassVar`, `typing.ClassVar`, `t.ClassVar`, with or without brackets, and as a string. If you read annotations as text, look for all of these, and do not take a class called `ClassVariance` for one.
- **`from __future__ import annotations`** turns every annotation into text. An annotation that was already quoted then has quotes *inside* the text. With this import, `__annotations__` is a plain dictionary in the class on every version, also from 3.14 on [claim:python.annotations.future-import].
- **Defaults** are ordinary class attributes. A list as a default is one list for all objects. `dataclass` refuses that, and offers `default_factory`.
- **A default before a required argument** cannot work: `def __init__(self, x=0, y)` is not valid Python. With inheritance, the default may come from the base class.
- **`inspect.Signature`** can check a call for you. `signature.bind(*args, **kwargs)` raises the same `TypeError` as a real function would.
- **Hooks see inherited values.** `cls.key` in `__init_subclass__` may come from a base class. Look into `vars(cls)` if you want to know what this class said itself.
- **Handing out internals.** `MappingProxyType(registry)` is a read-only *view*. It changes when the registry does. Copy first if you promise a snapshot.

## When not to use it

- **For shared behavior:** use a function, a base class with ordinary methods, or composition.
- **For a list of commands or plugins in one program:** a dictionary literal is the simplest registry. Everybody can see what is in it.
- **For plugins from other packages:** use entry points, which work without importing everything first. See [imports and plugins](../../6-systems/imports-and-plugins/lesson.md).
- **For records:** use `dataclasses`. Building your own teaches you how it works, and that is its only advantage.
- **To enforce style rules:** a linter or a type checker tells you before the program runs.

## Sources

- [Customizing class creation](https://docs.python.org/3/reference/datamodel.html#customizing-class-creation)
- [Annotations best practices](https://docs.python.org/3/howto/annotations.html)
- [annotationlib](https://docs.python.org/3/library/annotationlib.html), [PEP 649](https://peps.python.org/pep-0649/) and [PEP 749](https://peps.python.org/pep-0749/): why annotations are evaluated later
- [PEP 487](https://peps.python.org/pep-0487/): `__init_subclass__` and `__set_name__` as simpler alternatives to metaclasses
