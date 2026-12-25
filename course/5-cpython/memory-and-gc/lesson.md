# Memory and garbage collection

After this unit you can say why an object is still in memory, which of two mechanisms would free it, and how to prove it.

You need [errors-and-resources](../../1-semantics/errors-and-resources/) and [execution-and-source](../execution-and-source/) first. The language only promises that an object stays while you can reach it. When it goes is up to the implementation, so most of this unit is about CPython. An ID in brackets marks a statement that CI tests on every version.

## The model

An object can leave the memory in two ways:

1. **Reference counting.** Every object knows how many references to it exist. When the last one goes, the object is freed at once, in the middle of whatever is running. Then the references that *it* held go, and so on. This does nearly all of the work.
2. **The cyclic garbage collector.** If two objects refer to each other, their counts never reach zero, even if nobody else knows them. From time to time, the collector looks for such islands. It counts the references that come from inside a group of objects. If they explain all references that there are, nobody outside holds the group, and it can go.

So for every object that will not go away, there are two possible reasons, and they need different answers:

- **Somebody still refers to it.** Then neither mechanism may free it, and no call of `gc.collect()` helps. This is what people mean by a *leak* in Python: a cache, a list of listeners, a stored exception. You have to find the owner.
- **Nobody refers to it, but it is in a cycle.** It goes when the collector gets there. The question is only how much memory waits until then.

```python verified
import gc
import weakref


class Node:
    friend: "Node | None" = None


gc.disable()  # only for this example, so that nothing happens in between
alone, one, two = Node(), Node(), Node()
one.friend, two.friend = two, one
watch_alone, watch_one = weakref.ref(alone), weakref.ref(one)

del alone
assert watch_alone() is None  # the count was enough
del one, two
assert watch_one() is not None  # each still holds the other
gc.collect()
assert watch_one() is None
gc.enable()
```

A weak reference is the right instrument here, because it does not keep its object alive.

**Views are references, too.** A `memoryview` shows the bytes of another object without copying them. Slicing it gives another view of the same bytes. The owner of the bytes, for example a `bytearray`, knows that somebody is looking. As long as a view exists, it cannot change its size, because the bytes might have to move.

## Where the model stops

**The count is not what you think.** `sys.getrefcount(x)` includes references that you cannot see, or leaves some out. For a local variable, the answer went down by one in 3.14, because the interpreter no longer counts the reference that it uses for the call [claim:cpython.refcount.borrowed]. Some objects, such as `None`, are *immortal*: their count never changes [claim:cpython.refcount.immortal]. Use the count for experiments, never in a program.

**When the collector runs is not promised.** The normal build sorts objects by age. It looks at new objects after a certain number of them has been created [claim:cpython.gc.threshold], at older ones less often, and at all of them only when enough new ones have survived. So a cycle that has become old can stay for a long time [claim:cpython.gc.generations]. The free-threaded build has no ages, and looks at everything each time [claim:cpython.gc.generations].

**Even the algorithm changes.** Versions 3.14.0 to 3.14.4 had an *incremental* collector, which did its work in many small steps; 3.14.5 went back to the older one [claim:cpython.gc.incremental]. The program in [`experiments/collector_peak.py`](experiments/collector_peak.py) creates 400,000 cycles of about 2 kB each, one after the other. Measured on 25 December 2026, Linux x86-64 (WSL2), three runs each, which differed by at most 4 MB:

| Python | Compiler | Collector | Peak memory |
|---|---|---|---|
| 3.14.4, Ubuntu | GCC | incremental | 462 MB |
| 3.14.11, uv | Clang | by age | 50 MB |
| 3.15.3, uv | Clang | by age | 51 MB |
| 3.14.11 free-threaded, uv | Clang | no ages | 374 MB |

The first two rows differ in the collector, but also in the compiler and in who built them. Is the collector the reason? Think about how to find out before you read on.

You need an interpreter that differs in only one of these things. `uv` still offers its own build of the older release, made with Clang like the newer one. Measured on the same day, it needed 468 MB. So compiler and packaging are not the reason, and what is left is what changed between the two releases. `gc.get_threshold()` shows that the collector did, and the notes in the documentation of `gc` say how.

**Freed is not returned.** When an object goes, its memory is free for the next object of your program. The operating system may still count it as yours. So the size of a process often stays high after a peak, and that alone is no leak. A leak *grows*.

## Worked examples

### Where memory comes from

`tracemalloc` remembers for every block of memory which line has asked for it. Compare two moments, and the difference tells you what has been added:

```python verified
import tracemalloc

history: list[str] = []


def visit(number: int) -> None:
    text = f"page {number} " * 100
    history.append(text)


tracemalloc.start()
visit(0)
before = tracemalloc.take_snapshot()
for number in range(200):
    visit(number)
after = tracemalloc.take_snapshot()
tracemalloc.stop()

largest = after.compare_to(before, "lineno")[0]
assert largest.size_diff > 100_000
assert largest.traceback[0].lineno == 7  # the line that builds the text
```

Line 7 *creates* the text. It is not to blame. The reason that nothing goes away is `history`, in the line after it. Remember this for every report of this tool: it knows who asked for the memory, not who keeps it.

For the other question, ask the collector. `gc.get_referrers(obj)` finds the objects that refer to `obj`. Ask again for each of them, until you come to a name in your program. It searches all containers, so it is slow, and it also finds your own variables.

### Fails: the buffer that cannot grow

```python verified
buffer = bytearray(b"GET /index")
view = memoryview(buffer)
word = view[:3]
view.release()
try:
    buffer += b".html"
except BufferError as error:
    message = str(error)
assert message == "Existing exports of data: object cannot be re-sized"

word.release()
buffer += b".html"
assert buffer == b"GET /index.html"
```

`view` was released, and yet the buffer is locked. `word` is a view of its own, made by slicing, and has to be released as well. Overwriting bytes is always allowed; only a new size is not. In a long program, the view that you have forgotten may be in a variable of a function that has ended, if something still holds its frame.

Use `with memoryview(buffer) as view:`. Then the view ends with the block, no matter who still refers to it, and touching it later raises `ValueError`. That is much better than a view that quietly shows the bytes of the next message.

### A table that forgets by itself

Many leaks are caches: a dictionary from a name to an object, which nobody ever cleans up. If the cache should only *find* objects and not keep them, let it hold them weakly:

```python verified
from weakref import WeakValueDictionary


class Image:
    def __init__(self, path: str) -> None:
        self.path = path


loaded: WeakValueDictionary[str, Image] = WeakValueDictionary()


def load(path: str) -> Image:
    image = loaded.get(path)
    if image is None:
        image = loaded[path] = Image(path)
    return image


logo = load("logo.png")
assert load("logo.png") is logo
assert len(loaded) == 1
del logo
assert len(loaded) == 0  # nobody used it any more
```

This only works at once if reference counting can free the object. An `Image` that is part of a cycle would stay in the table until the collector finds it. The usual cycles are hidden ones: `self.handler = self.on_click` stores a bound method, and a bound method refers to `self`. A stored exception refers to its traceback, the traceback to frames, and a frame to all variables, `self` included.

## Edge cases

- **Look twice before you call it a leak.** The first requests fill caches, compile patterns and import modules. Warm up, call `gc.collect()`, and compare several equal rounds. Only what grows in *every* round is a leak.
- **The instrument needs memory, too.** Snapshots show up in the next snapshot. Filter out `tracemalloc` and your own file.
- **Leaving early.** Code that removes something at the end of a function does not run after `return` or an exception. If a registration must end, use `finally` or `with`.
- **A read-only view** of a `bytearray` (`view.toreadonly()`) stops the receiver from writing, not the owner. The bytes can still change under it.
- **`struct.unpack_from(buffer, position)`** reads numbers from the middle of a buffer without slicing, so there is no view to release.
- **Generators own things.** What a suspended generator has in its variables stays until it goes on, is closed, or is freed. A `for` loop with `break` does not close it; that happens when its last reference goes.

## When not to use it

- **`gc.collect()` as a repair.** If somebody holds the object, it does nothing. If nobody does, the collector would have come anyway. It belongs in tests and measurements.
- **`gc.disable()` for speed.** It can pay off in a short program that creates many objects and no cycles. In a service it turns every cycle into a real leak. Measure both, time and memory.
- **Weak references everywhere.** If you do not know who owns an object, weak references hide that question. Decide who owns it first.
- **Views for small pieces.** A view is an object, too, and somebody has to release it. Copying a few hundred bytes is simpler and about as fast. Views pay off when large data goes through several hands.
- **`__del__` for cleaning up.** You do not control when it runs. Use `with`; see `errors-and-resources`.

## Sources

- [gc](https://docs.python.org/3/library/gc.html), [weakref](https://docs.python.org/3/library/weakref.html), [tracemalloc](https://docs.python.org/3/library/tracemalloc.html)
- [memoryview](https://docs.python.org/3/library/stdtypes.html#memoryview) and the [buffer protocol](https://docs.python.org/3/c-api/buffer.html)
- [Garbage collector design](https://github.com/python/cpython/blob/v3.15.3/InternalDocs/garbage_collector.md), which explains the algorithm with pictures
- [PEP 683: Immortal objects](https://peps.python.org/pep-0683/)
