# Free-threading

After this unit you can say what the GIL was hiding in a piece of code, test for it on purpose, and measure whether threads bring anything on a given build.

You need [threads-and-races](../threads-and-races/) first. This unit is about one implementation, so statements are about CPython unless they are marked otherwise. An ID in brackets marks a statement that CI tests on every version.

## The model

CPython has two builds [claim:cpython.free-threading.build-flag]. In the **normal** build, a global interpreter lock (GIL) lets one thread at a time run Python code. In the **free-threaded** build there is no such lock, and threads run Python code at the same time on several cores. It is a separate program: `python3.14t` instead of `python3.14`, or `uv run --python 3.14t`. Since 3.14 it no longer calls itself experimental [claim:cpython.free-threading.not-experimental], but it is still optional, and most installations do not have it.

Two questions about a running interpreter sound alike and are not:

- *Can* this build run without a GIL? `sysconfig.get_config_var("Py_GIL_DISABLED")` tells you [claim:cpython.free-threading.build-flag].
- Is the GIL off *now*? `sys._is_gil_enabled()` tells you, from 3.13 on [claim:cpython.free-threading.gil-state]. A free-threaded build turns the GIL back on when you import an extension module that has not declared support for free-threading.

What stays the same matters more: **the rules of the language do not change.** Code with a race was wrong before. What changes is how often you see it.

## Where the model stops

**The GIL never protected your invariants.** It protected the interpreter's own data: reference counts, the inside of a list or a dict. On the free-threaded build, small locks inside each object do that job. So on both builds, a single `list.append` is whole and a list does not break. And on both builds, "check, then act" is two steps.

**What the GIL did was hide.** A thread keeps the GIL for up to 5 milliseconds, which is long enough for most short operations to finish undisturbed. Measured on 25 December 2026, Linux x86-64, 8 CPUs. Four threads start together and ask an unprotected registry for the same name, 300 times:

| Build | Rounds in which two threads got different objects |
|---|---|
| 3.12.16, 3.13.18, 3.14.11, 3.15.3 | 0 of 300 on each |
| 3.14.11 free-threaded | 10 of 300 |

**Not everything built-in is safe to share.** An iterator remembers a position, and moving it forward is "read, add, write". On free-threaded builds, threads that share one iterator over a list get some items twice. With a `range`, the same happens on 3.14, but no longer on 3.15 [claim:cpython.free-threading.shared-iterators-repeat]. On a normal build that does not happen. Give each thread its own iterator, or hand out work through a queue.

**Faster is not automatic.** The same machine, 4 pieces of pure Python arithmetic, median of 5:

| Build | One after the other | In 4 threads |
|---|---|---|
| 3.14.11 | 394 ms | 394 ms |
| 3.14.11 free-threaded | 406 ms | 144 ms |

A speed-up of 2.8 with 4 threads is a good case, because the threads share nothing. Threads that keep updating one shared object spend their time waiting for each other. Measure your own workload, on both builds, before you decide.

## Worked examples

### Fails: a registry that passes its tests

```python verified
import threading


class Connections:
    def __init__(self) -> None:
        self.opened = 0
        self._by_host: dict[str, str] = {}
        self.window = lambda: None  # lets the test step in at the bad moment

    def get(self, host: str) -> str:
        if host not in self._by_host:
            self.window()
            self.opened += 1
            self._by_host[host] = f"connection {self.opened}"
        return self._by_host[host]


connections = Connections()
threads = [threading.Thread(target=connections.get, args=("db",)) for _ in range(20)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
lucky = connections.opened  # 1 on almost every run with a GIL, so this test proves little

connections = Connections()
both_have_checked = threading.Barrier(2)
connections.window = both_have_checked.wait
threads = [threading.Thread(target=connections.get, args=("db",)) for _ in range(2)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
assert connections.opened == 2  # always, on every build
```

The first test starts twenty threads and still says almost nothing. The second one needs two threads and shows the defect every time. When you move code to a free-threaded build, write tests of the second kind. They fail on your normal build too, where you have your debugger and your habits.

### Which moments are bad?

For real code you rarely know where to put the barrier. You can try all moments instead. The contracts of this unit run your method again and again. Each time, a second thread interferes just before one bytecode instruction, then before the next one, and so on. That splits even a single line:

```python verified
import dis


def add_one(uses: dict[str, int], name: str) -> None:
    uses[name] += 1


names = [instruction.opname for instruction in dis.get_instructions(add_one)]
read = next(i for i, name in enumerate(names) if name.startswith("BINARY"))
write = names.index("STORE_SUBSCR")
assert read < write  # there is room for another thread between the two
```

Another way to find candidates is to read. Go through a class and mark every method that reads or writes shared state in **more than one step**. Then ask for each pair of methods: what if the second one runs in the middle of the first? Methods that only read are on the list, too.

### Measuring without fooling yourself

- Do the same total work both ways: four calls in a row against four calls in four threads.
- Make sure that the threads really overlap. If one thread takes two short tasks, you have measured three threads.
- Alternate the variants, and keep all samples.
- Record the build, and whether the GIL was on **after** the work. An import inside the work may have turned it on.

```python verified
import sys
import sysconfig

can_run_without = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
probe = getattr(sys, "_is_gil_enabled", None)  # does not exist on 3.12
is_on = True if probe is None else probe()
assert is_on or can_run_without  # the GIL can only be off if the build allows it
```

You can force the state for an experiment: `python3.14t -X gil=1` switches the GIL on in a free-threaded build. That compares two states of the *same* build, which removes other differences.

### A difference that is not about speed

Free-threaded builds also change what a new thread knows. There, a thread starts with a copy of the `contextvars` context of whoever started it. On normal builds it starts with an empty context [claim:cpython.free-threading.thread-context].

```python verified
import sys
import threading
from contextvars import ContextVar

language: ContextVar[str] = ContextVar("language", default="unset")
language.set("en")
seen: list[str] = []
thread = threading.Thread(target=lambda: seen.append(language.get()))
thread.start()
thread.join()
inherits = getattr(sys.flags, "thread_inherit_context", 0)
assert seen == ["en" if inherits else "unset"]
```

For a thread that does one job, inheriting is usually what you want. For a thread that lives longer than the job that started it, such as a worker in a pool, it is a trap: the worker keeps the context of its *first* customer. Code that must behave the same on every build passes the context itself. `contextvars.copy_context()` takes a copy now, and `copy.run(function)` runs something in it later. A context can be entered only once at a time, so take a new copy for each job.

## Edge cases

- **Creating something on first use** is the most common check-then-act. If it is cheap, create it in `__init__` and the problem is gone.
- **`+=` on shared state** is a read and a write, for attributes, for dictionary entries and for globals.
- **Two containers that belong together** need one lock around both changes. A reader without the lock sees one changed and the other not.
- **Looping over a dict** while another thread adds a key raises `RuntimeError`. Make a copy under the lock and loop over the copy.
- **Replacing one reference** to an object that never changes is safe. Reading it twice is not, because the two reads may give different objects.
- **`functools.cached_property`** has no lock. Two threads can both compute the value [claim:functools.cached-property.no-lock].
- **Third-party extensions** may not support the build. Then there is no wheel for it, or importing the module turns the GIL on with a warning. Check `sys._is_gil_enabled()` in a smoke test (ecosystem).
- **A few operations are documented as thread-safe.** Rely on documentation, not on "it is written in C". For everything else, take a lock.

## When not to use it

- **When threads only wait.** For network and disk work, a normal build is just as good.
- **When your main dependencies do not support it.** One unsupported extension brings the GIL back for the whole process.
- **When processes already work.** They give the same parallelism on every build and keep failures apart. See [processes](../processes/).
- **As a way to test for races only.** It shows more of them, but a forced interleaving shows them every time, on every build.

## Sources

- [Python support for free threading](https://docs.python.org/3/howto/free-threading-python.html)
- [PEP 703](https://peps.python.org/pep-0703/) (the design) and [PEP 779](https://peps.python.org/pep-0779/) (supported status)
- [`-X gil` and `-X thread_inherit_context`](https://docs.python.org/3/using/cmdline.html#cmdoption-X)
- [contextvars](https://docs.python.org/3/library/contextvars.html)
