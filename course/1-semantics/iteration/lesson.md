# Iteration

After this unit you can process data that does not fit into memory or never ends, and you can say for every generator who closes it.

Statements describe the language unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version; CI tests it on every version.

## The model

Two words are easy to mix up:

- **An iterable** can be asked for an iterator: `iter(x)` calls `x.__iter__()`. A list is an iterable. Each `iter()` starts at the beginning.
- **An iterator** has a position. `next(it)` calls `it.__next__()`, which returns the next item, or raises `StopIteration` at the end. An iterator can be used up. It is also an iterable, whose `__iter__` returns itself.

A `for` loop calls `iter()` once and `next()` until `StopIteration`. That is all.

**A generator** is the easiest way to write an iterator. Calling a function with `yield` runs *none* of its code. It returns a generator, which is paused before the first line. Each `next()` runs it to the next `yield` and pauses it there, with all of its local variables.

```python verified
from collections.abc import Iterator

log: list[str] = []

def countdown(start: int) -> Iterator[int]:
    log.append("started")
    while start:
        yield start
        start -= 1
    log.append("ended")

numbers = countdown(2)
assert log == []              # calling it ran nothing
assert next(numbers) == 2
assert log == ["started"]
assert list(numbers) == [1]   # the rest
assert log == ["started", "ended"]
assert list(numbers) == []    # used up
```

So a chain of generators works like an assembly line. An item goes through all of the steps before the next one is read, and only a few items exist at any time.

## Where the model stops

**A pause is not an end.** If a generator is paused inside of `with` or `try ... finally`, the cleanup has not happened. It happens when the generator goes on to its end, or when somebody calls its `close()`. Leaving a loop with `break` does neither.

**"Somebody will clean up" is not a promise.** When nobody refers to a generator any more, CPython closes it at once [claim:cpython.generators.closed-with-last-reference]. Another reference, for example in a traceback, delays that for an unknown time, and other implementations do it later in any case.

**Lazy errors come late.** A mistake in the arguments of a generator shows up at the first `next()`, maybe in quite another part of the program. If you want to check arguments at the call, do it in an ordinary function that returns the generator.

**Laziness ends somewhere.** `sorted`, `list`, `set`, `max`, `reversed` and `*args` need all items. One of them in the chain, and an endless stream never gets past it.

## Worked examples

### Fails: a file that stays open

```python verified
from collections.abc import Iterator

class Connection:
    def __init__(self) -> None:
        self.is_open = False

    def __enter__(self) -> "Connection":
        self.is_open = True
        return self

    def __exit__(self, *details: object) -> None:
        self.is_open = False

connection = Connection()

def rows() -> Iterator[int]:
    with connection:
        yield 1
        yield 2

stream = rows()
for row in stream:
    break
assert connection.is_open      # "with" is still waiting for the generator to go on

stream.close()
assert not connection.is_open

never_started = rows()
never_started.close()          # nothing to clean up: "with" was never reached
assert not connection.is_open
```

`close()` raises `GeneratorExit` at the `yield` where the generator is paused. `with` and `finally` then do their work. For the caller, `contextlib.closing` makes this one line, also if there is an error in the loop:

```python verified
from contextlib import closing

closed: list[str] = []

def lines():
    try:
        yield from ("a", "b", "c")
    finally:
        closed.append("closed")

with closing(lines()) as stream:
    first = next(stream)
assert (first, closed) == ("a", ["closed"])
```

Look at the last part of the first example again. A generator that has not started has not opened anything. But if it was *given* something to look after, such as another iterator, then closing it does not run its `finally`, and that something stays open. If that matters, make sure that the generator has started: let the function around it run it up to a first `yield` inside of `try`.

### Who owns the item?

```python verified
from collections.abc import Iterator

def pairs(items: list[int]) -> Iterator[list[int]]:
    pair = [0, 0]
    for left, right in zip(items[::2], items[1::2]):
        pair[0], pair[1] = left, right
        yield pair

assert [sum(pair) for pair in pairs([1, 2, 3, 4])] == [3, 7]   # looks right
assert list(pairs([1, 2, 3, 4])) == [[3, 4], [3, 4]]           # is wrong
```

The generator yields one list again and again. Whoever uses it at once gets the right numbers. Whoever keeps it finds out later that all pairs are the last one. Yield a new object each time, or an immutable one such as a tuple.

### Looking ahead

Sometimes you have to know what comes next before you can decide. Reading an item takes it away from everybody else, so the code that has read it must keep it for later:

```python verified
from collections.abc import Iterable, Iterator
from itertools import chain

def split_header(lines: Iterable[str]) -> tuple[list[str], Iterator[str]]:
    """Separate the comment lines at the beginning from the rest."""
    iterator = iter(lines)
    header: list[str] = []
    for line in iterator:
        if not line.startswith("#"):
            return header, chain([line], iterator)  # put it back in front
        header.append(line)
    return header, iter(())

header, body = split_header(["# a", "# b", "1", "2"])
assert header == ["# a", "# b"]
assert list(body) == ["1", "2"]
```

`itertools.takewhile` would have lost the line `"1"`: it reads the first line that does not fit and throws it away. The same happens to the first of the shorter inputs when `zip` stops.

### The tools in the library

| You want | Use | Watch out for |
|---|---|---|
| a part of a stream | `islice(it, 10)` | it moves the position of `it` |
| groups of a fixed size | `batched(it, 3)` | `strict=True` from 3.13 [claim:itertools.batched.strict] |
| runs of equal keys | `groupby(it, key)` | only neighbors; the group is used up when you go on |
| several streams, one after the other | `chain.from_iterable(its)` | |
| several sorted streams as one | `heapq.merge(*its)` | the inputs must be sorted |
| neighbors | `pairwise(it)` | |
| two readers for one stream | `tee(it)` | keeps everything that only one of them has read |

`groupby` surprises nearly everybody once. It starts a new group whenever the key changes, so the input has to be sorted by the key if you want each key once.

A heap is the tool behind `merge`: it always gives you the smallest element, and exchanging that costs only a few comparisons. If you put tuples into a heap and the first parts are equal, the next parts are compared. So put a number that is different for each entry before anything that cannot be compared.

## Edge cases

- **`StopIteration` inside of a generator** becomes a `RuntimeError`. A bare `next(it)` in a generator is therefore a bug waiting for an empty input. Use `next(it, default)`, or a `for` loop.
- **False values.** `while item := next(it, None)` stops at the first `0`, empty text or `None`. Compare with a marker of your own.
- **An iterator that has ended** should go on raising `StopIteration`. Some sources misbehave if they are asked again, so remember that the end was there.
- **An empty input** gives no batches, no groups and no maximum. Decide what that means.
- **Memory.** "It uses a generator" does not mean "it uses little memory". A dictionary of everything that is still open can grow as well. Say what the size depends on.
- **Changing a list during a loop** skips items. Changing a dict raises `RuntimeError`.
- **A generator in two threads** raises `ValueError: generator already executing`.
- **Fast enough.** If each item makes you look at all open things, the work grows with the product of both. Often one order is enough: keep them sorted by what is due first, and stop at the first that is not due.

## When not to use it

- **For small data that is used several times:** return a list. An iterator that has been used up looks like an empty list, and that is a bug which nobody sees.
- **When the caller needs the length, or random access.**
- **When the resource must be closed at a certain time:** let the caller open it, and pass the open file in. Then there is one owner less to think about.
- **`tee` for a second look at everything:** if one reader goes through all of it first, `tee` stores all of it. A list is simpler.
- **A class with `__iter__` and `__next__`:** a generator does the same in a quarter of the lines, unless you need other methods as well.

## Sources

- [Iterator types](https://docs.python.org/3/library/stdtypes.html#iterator-types) and [generator methods](https://docs.python.org/3/reference/expressions.html#generator-iterator-methods)
- [itertools](https://docs.python.org/3/library/itertools.html), with its recipes, and [heapq](https://docs.python.org/3/library/heapq.html)
- [contextlib.closing](https://docs.python.org/3/library/contextlib.html#contextlib.closing)
- [PEP 479](https://peps.python.org/pep-0479/): why `StopIteration` does not leak out of generators
- [Generator tricks for systems programmers](https://www.dabeaz.com/generators/) by David Beazley
