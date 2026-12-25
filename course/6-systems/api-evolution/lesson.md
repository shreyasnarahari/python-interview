# API evolution

After this unit you can change a library without surprising the people who use it, tell a compatible change from a breaking one, and prove it by running their code.

You need [operators-and-containers](../../2-object-model/operators-and-containers/), [typing](../../3-engineering/typing/) and [packaging](../../3-engineering/packaging/). Most of this unit is about promises between people. Statements about Python are marked, and an ID in brackets marks one that CI tests on every version.

## The model

An interface is a promise. It says what a caller may do, and what the caller can count on. A new version is compatible if every program that kept its side of the old promise still works.

For a function, that gives a simple rule. **Ask for the same or less, and give the same or more.**

| | Compatible | Breaking |
|---|---|---|
| Arguments | accept more types; add an optional one | accept fewer; add a required one; rename one |
| Result | a subclass, with more attributes | another type, even a "better" one; `None` in new cases |
| Errors | a subclass of the documented class | another class; an error where there was a result |
| Behavior | faster; an order that was never promised | another default; other results for the same call |

The rule turns around where the *caller* writes the code that *you* call: a callback, or a class that users extend. There, what you pass to them is your side, and what you expect back is theirs. If a base class that others implement gets a new abstract method, every one of these implementations breaks.

Version numbers write the promise down. In *semantic versioning*, `2.4.1` means: the last number changes for repairs, the middle one for additions, and the first one if something breaks. The number does not make a release compatible. It only says what the author believes.

```python verified
from collections.abc import Iterable, Sequence


def longest_1_0(words: Sequence[str]) -> str:
    return max(words, key=len)


def longest_1_1(words: Iterable[str], *, default: str = "") -> str:
    """Accepts more, and has an optional argument."""
    return max(words, key=len, default=default)


for longest in (longest_1_0, longest_1_1):
    assert longest(["a", "abc", "ab"]) == "abc"
assert longest_1_1(word for word in ("x", "yy")) == "yy"
```

Is this change compatible? For lists with words, yes. For an empty list, 1.0 raised `ValueError`, and 1.1 returns `""`. If the documentation promised the error, somebody may have written `except ValueError` for this case. Look at the edges of a change, not at its middle.

## Where the model stops

**People depend on what they see, not on what you promised.** With enough users, somebody depends on everything: the order of a dictionary, the text of an error, a name with an underscore. This is known as Hyrum's law. You are allowed to change such things in a minor release. But if you know that many depend on one, being right does not help them.

**What is public?** Say it, or your users will decide. Names in the documentation and in `__all__` are public. Names with an underscore are not. The name of a parameter is public if callers can use it; put `/` after parameters whose names you want to be free to change, and `*` before those whose order you want to be free to change.

**Types are an interface, too.** A function that accepts the same values with a new annotation can fail the type check of a user who treats that as an error. The other way round, the checker does not see a changed default.

**Your dependencies are part of the promise.** Requiring a newer Python, or a newer major version of another library, can make an update impossible for some users. Tools handle this if the metadata is right, so it is not a breaking change in the strict sense. It still belongs into the announcement.

## Worked examples

### A deprecation has three steps

You want to remove something. First you add the replacement. Then you warn whoever uses the old way, for at least one release. Only then do you remove it, in a major release.

```python verified
import warnings


class Timer:
    def __init__(self, seconds: float) -> None:
        self.seconds = seconds

    @property
    def millis(self) -> int:
        warnings.warn(
            "Timer.millis is deprecated since 1.3 and goes away in 2.0: use Timer.seconds",
            DeprecationWarning,
            stacklevel=2,
        )
        return round(self.seconds * 1000)


with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    assert Timer(1.5).millis == 1500
assert caught[0].lineno == 20  # the line above, not the one in the class
```

A useful warning says what is old, since when, until when, and what to do instead. `stacklevel=2` makes it point to the caller. That is not only friendlier. Without options, Python shows a `DeprecationWarning` only if it points into the program that was started, and hides it in libraries [claim:stdlib.warnings.shown-in-main]. A warning that points into your own library is therefore seen by nobody. `pytest` shows all of them, which is how other library authors find out.

For whole functions and classes, `warnings.deprecated` does this from 3.13 on [claim:stdlib.warnings.deprecated]. Type checkers and editors understand it as well, and strike the name through. On older versions, `typing_extensions` has the same decorator.

### Fails: the better return type

```python verified
from collections.abc import Iterator

LOG = ["start", "work", "stop"]


def events_1_0() -> list[str]:
    return list(LOG)


def events_1_1() -> Iterator[str]:
    return iter(LOG)  # "saves memory"


def client(events: object) -> str:
    found = events()
    total = sum(1 for _ in found)
    return f"{total} events, the last one is {[*found][-1]}"


assert client(events_1_0) == "3 events, the last one is stop"
try:
    client(events_1_1)
except IndexError as error:
    message = str(error)
assert message == "list index out of range"
```

The client does nothing wrong. A list can be read twice, and an iterator is empty after the first time. Note where the error shows up: not in the library, not in the call, but later, with a message that mentions neither. Had the client only asked for the number of events *after* reading them, it would have got 0, and no error at all.

If you want to change a return type, give the new behavior a new name (`iter_events`), and keep the old one.

### Let the old tests decide

Whoever changes the code also changes its tests. So the tests of the new version cannot tell you whether the old promise still holds. Keep the tests of each release, and run them against every later one:

```python verified
from types import SimpleNamespace


def tests_of_1_0(library: SimpleNamespace) -> None:
    assert library.slug("Hello World") == "hello-world"
    try:
        library.slug("")
    except ValueError:
        pass
    else:
        raise AssertionError("an empty title is an error")


def slug_1_0(title: str) -> str:
    if not title:
        raise ValueError("a title is required")
    return title.lower().replace(" ", "-")


def slug_1_1(title: str, separator: str = "-") -> str:
    return separator.join(title.lower().split())


tests_of_1_0(SimpleNamespace(slug=slug_1_0))
try:
    tests_of_1_0(SimpleNamespace(slug=slug_1_1))
    verdict = "compatible"
except AssertionError as error:
    verdict = str(error)
assert verdict == "an empty title is an error"
```

Run them against the *installed* package, as in `packaging`, and turn on warnings. Then you also see what the old clients will hear from you.

## Edge cases

- **Two names for one argument.** While both work, somebody will pass both. Raise `TypeError`, as Python does for any argument that is given twice. Do not silently prefer one.
- **Warn before you work.** If a user turns warnings into errors, a function that has already changed something and then raises is worse than either.
- **Async functions.** The caller is the one who *calls*, not the one who awaits: a coroutine can be awaited far away, by the event loop. Tools also ask `inspect.iscoroutinefunction`, and a plain wrapper makes the answer wrong. `inspect.markcoroutinefunction` repairs that.
- **Tuples with names.** A new field in a `NamedTuple` breaks everybody who unpacks it, even if the field has a default. A `dataclass` can grow, because nobody can unpack it.
- **A subclass can stand for its parent**, in results and in errors. The reverse is not true.
- **Names that move.** A module can have a function `__getattr__(name)`. It is called for names that are missing, and can warn and return the object from its new place.
- **Data that was saved.** Files, messages and pickles of the old version are clients as well. Read them in a test.

## When not to do it

- **Nobody uses it yet.** Before `1.0`, or in a program that is not a library, change things and repair all callers in one step. A deprecation without callers is only work.
- **A security problem.** If the old behavior harms people, break it, say so, and explain what to do.
- **Keeping everything for ever.** Each old way costs tests, documentation and explanations. A removal that was announced clearly and has a replacement is honest. Decide on a date, and keep to it.
- **A second function for each small wish.** `load`, `load2` and `load_ex` are compatible and unusable.

## Sources

- [warnings](https://docs.python.org/3/library/warnings.html), [PEP 702: Marking deprecations using the type system](https://peps.python.org/pep-0702/)
- [PEP 387: Backwards compatibility policy](https://peps.python.org/pep-0387/), the rules that Python itself follows
- [Semantic Versioning](https://semver.org/) and [Hyrum's law](https://www.hyrumslaw.com/)
- [PEP 562: Module `__getattr__`](https://peps.python.org/pep-0562/)
