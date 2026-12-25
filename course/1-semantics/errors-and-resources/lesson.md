# Errors and resources

After this unit you can say for every error where it is handled and what is cleaned up on the way there, and you do not lose an error, not even when several things fail at once.

Statements describe the language unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

An exception leaves one block after the other, from the inside to the outside, until an `except` clause fits. On the way, every `finally` runs, and every `with` calls the `__exit__` of its manager. If nothing fits, the program ends with a traceback.

So there are two jobs, and most code has only one of them:

- **Clean up:** put something back in order, whatever happens. That is what `with` and `finally` are for. It does not need to know the error.
- **Handle:** know what to do about *this* error. That is what `except` is for. If you do not know what to do, let it pass. Somebody further out may know.

A **context manager** ties a resource to a block. `__enter__` gets it, `__exit__` gives it back. `__exit__` receives the error, or three times `None`. If it returns something true, the error is gone. With `@contextmanager` (library), you write both halves as one function around a `yield`:

```python verified
from collections.abc import Iterator
from contextlib import contextmanager

log: list[str] = []


@contextmanager
def lock(name: str) -> Iterator[str]:
    log.append(f"lock {name}")
    try:
        yield name
    finally:
        log.append(f"unlock {name}")


try:
    with lock("a"), lock("b"):
        raise ValueError("in the block")
except ValueError:
    log.append("handled")
assert log == ["lock a", "lock b", "unlock b", "unlock a", "handled"]
```

The error appears at the `yield`. Without `try` and `finally`, the second half would not run. Resources are given back in reverse order, because a later one may depend on an earlier one.

**Errors form a tree.** `except OSError` also catches `FileNotFoundError`. At the root is `BaseException`. Directly below it are `Exception` and a few that do not mean "something went wrong": `KeyboardInterrupt`, `SystemExit`, and `asyncio.CancelledError`. They mean "stop". `except Exception` lets them pass, and that is right.

## Where the model stops

**`finally` can swallow an error.** If the `finally` block itself executes `return`, `break` or `continue`, the error that was on its way is gone, without a trace. From 3.14, Python warns about that [claim:python.finally.return-warning].

**Cleaning up can fail as well.** Then there are two errors, and only one can be raised. Python raises the new one and keeps the old one in its `__context__`. The traceback shows both, but `except` sees only the new one.

**An atomic replacement is not a safe one.** `os.replace` promises that a reader sees the old file or the new one, never a mixture. It does not promise that the new content is on the disk. After a power failure, there may be a new name with nothing behind it. Whoever needs more calls `os.fsync` for the file, *before* the replacement. For the new name to survive as well, the folder has to be synced after it (on POSIX systems).

## Worked examples

### Fails: the job that is always successful

```python verified
import warnings

source = """
def save(records):
    written = 0
    try:
        for record in records:
            written += int(record)
    finally:
        return written
"""
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    exec(source)

assert save(["1", "2"]) == 3
assert save(["1", "oops", "2"]) == 1  # where is the ValueError?
assert save(None) == 0  # and this TypeError?
```

`return` in `finally` ends the function normally, whatever was on its way. The caller gets a plausible number. Put the `return` after the `finally` block. Then it is reached only if nothing went wrong.

Two relatives of this mistake: `except: pass`, which catches even `KeyboardInterrupt`, and an `__exit__` that returns `True` or some other true value by accident.

### Say what it means, and keep the reason

```python verified
class ConfigError(Exception):
    """The configuration cannot be used."""


def read_port(config: dict[str, str]) -> int:
    try:
        return int(config["port"])
    except KeyError as error:
        raise ConfigError("the setting 'port' is missing") from error
    except ValueError as error:
        raise ConfigError(f"the port must be a number, not {config['port']!r}") from error


try:
    read_port({"port": "http"})
except ConfigError as error:
    assert str(error) == "the port must be a number, not 'http'"
    assert isinstance(error.__cause__, ValueError)
```

The caller of `read_port` thinks in settings, not in dictionaries. So the error should do the same. `from error` keeps the original as `__cause__`, and the traceback shows it. Without `from`, Python notes it as `__context__`, "while handling this, another error occurred", which sounds like an accident. `from None` hides it.

Keep the `try` block small. If ten lines are in it, the `KeyError` may come from any of them. What should run only after success belongs into `else`.

The name after `as` disappears at the end of the clause. If you need the error later, bind it to another name.

### Several errors at once

If a job goes on after a failure, there can be many errors at the end. An `ExceptionGroup` holds them all. `except*` takes out those of one type, and passes the rest on:

```python verified
def check(records: list[str]) -> list[int]:
    numbers, errors = [], []
    for position, record in enumerate(records):
        try:
            numbers.append(int(record))
        except ValueError as error:
            error.add_note(f"in record {position}")
            errors.append(error)
    if errors:
        raise ExceptionGroup("some records are wrong", errors)
    return numbers


assert check(["1", "2"]) == [1, 2]
notes: list[str] = []
try:
    check(["1", "x", "3", "y"])
except* ValueError as group:
    notes = [error.__notes__[0] for error in group.exceptions]
assert notes == ["in record 1", "in record 3"]
```

- Inside of `except*`, the name is always bound to a *group*, also if there was only one error.
- `ExceptionGroup` takes only `Exception`s. If a `KeyboardInterrupt` is among them, use `BaseExceptionGroup`. It returns an `ExceptionGroup` by itself if all of them are ordinary.
- `except ValueError` without the star does not find a `ValueError` *in* a group.
- `add_note` adds text to an error without changing its type. The traceback shows it.

### When you do not know in advance what to clean up

```python verified
from contextlib import ExitStack

log: list[str] = []


def open_all(names: list[str]) -> ExitStack:
    with ExitStack() as stack:
        for name in names:
            if name == "broken":
                raise OSError(name)
            log.append(f"open {name}")
            stack.callback(log.append, f"close {name}")
        return stack.pop_all()  # all went well: the caller has to close them


with open_all(["a", "b"]):
    log.append("use")
assert log == ["open a", "open b", "use", "close b", "close a"]

log.clear()
try:
    open_all(["a", "broken"])
except OSError:
    pass
assert log == ["open a", "close a"]
```

`ExitStack` (library) behaves exactly as nested `with` statements would, for any number of managers. That includes what happens to errors: if a cleanup fails, its error replaces the one before.

## Edge cases

- **`__enter__` fails.** Then `__exit__` is not called, because there is nothing to give back. If `__enter__` has already done half of its work, it must undo that half itself.
- **Temporary files** belong into the same folder as their target. Renaming is atomic only within one file system. Give each one a name of its own, or two processes write into the same file.
- **Permissions.** A new file gets the usual permissions, and one from `tempfile` only those for its owner. After the replacement, the target has the permissions of the *new* file. Copy them from the old one if they matter.
- **Which `except` counts?** The first one that fits, from top to bottom. So write the special types before the general ones.
- **Several types in one clause:** `except (KeyError, ValueError):`. From 3.14, the parentheses may be left out if there is no `as` [claim:python.except.without-parentheses].
- **`raise` alone** raises the current error again with its old traceback. `raise error` works as well, and adds a line.
- **`str(KeyError("x"))`** is `"'x'"`, with quotes, because it shows the key as it is.
- **`contextlib.suppress(FileNotFoundError)`** says in one line that an error does not matter. Use it for a single statement.
- **`sys.exit()`** raises `SystemExit`. A bare `except` keeps the program alive.

## When not to use it

- **`except Exception` around everything:** only at the very top of a program or of a task, where the error is logged and the next piece of work begins.
- **Exceptions for a normal result:** "not found" can be `None`, if every caller has to expect it.
- **Retrying:** only for errors that can go away by themselves, such as a timeout. A `NameError` stays.
- **An exception class for every message:** a new type pays off if somebody wants to catch it.
- **A temporary file for every write:** for a log or a cache that can be created again, writing directly is enough.

## Sources

- [Errors and exceptions](https://docs.python.org/3/tutorial/errors.html) and [built-in exceptions](https://docs.python.org/3/library/exceptions.html), with the tree
- [The `with` statement](https://docs.python.org/3/reference/compound_stmts.html#the-with-statement) and [contextlib](https://docs.python.org/3/library/contextlib.html)
- [PEP 654](https://peps.python.org/pep-0654/): exception groups and `except*`
- [PEP 765](https://peps.python.org/pep-0765/): why `return` in `finally` gets a warning
- [Files are hard](https://danluu.com/file-consistency/) by Dan Luu, on what "written" means
