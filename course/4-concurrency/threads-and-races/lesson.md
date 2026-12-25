# Threads and races

After this unit you can name the invariant that a lock protects, force a race on purpose instead of waiting for it, and design locking so that a deadlock cannot happen.

Statements describe the standard library unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version or on CPython; CI tests it on every version.

## The model

Threads share all objects. Each thread runs its own code from top to bottom, and between any two steps the operating system may let another thread run for a while. "Step" does not mean "line". Even `box.count += 1` is several steps: read the attribute, add one, write the attribute (CPython) [claim:cpython.bytecode.increment-reads-then-writes].

So the question is never "is this line atomic?". The question is: **what must be true whenever another thread can look?** That statement is the *invariant*. Some examples:

- `count` equals the number of finished calls.
- The sum of all accounts never changes.
- A key is in `values` or in `running`, never in both.

Between the first and the last step of a change, the invariant is broken. A **race** is a second thread that looks or writes in that window. A **lock** closes the window: every thread that reads or changes the state takes the same lock first, and the holder restores the invariant before it lets go.

Three rules follow:

1. A lock protects an invariant, not a variable. If two attributes belong together, one lock covers both.
2. Readers need the lock too, unless they read a single reference to something that never changes.
3. The lock belongs next to the data, and lives as long as the data does. A lock that is created inside the method protects nothing.

## Where the model stops

**"It works" proves nothing.** On builds with a GIL, CPython changes threads only at certain points, and after about 5 milliseconds [claim:cpython.threads.switch-interval]. Many races therefore need extreme bad luck. This is four threads that increment one attribute 1,000 times each, without a lock, 40 runs per build (Linux x86-64, 25 December 2026):

| Build | Runs with the right total |
|---|---|
| 3.12.16, 3.13.18, 3.14.11 and 3.15.3 | 40 of 40 on each |
| 3.14.11 free-threaded | 0 of 40 |

The code is wrong on all of them. The language promises nothing here, and the GIL only hides the problem. Testing a race by starting many threads and hoping is therefore a bad test. The worked examples show a good one.

**Locks do not compose.** Two pieces of code can each be correct and still deadlock together. See the failing example below.

**Threads do not make Python code faster on builds with a GIL**, because only one thread runs Python code at a time (CPython) [claim:cpython.gil.one-thread-at-a-time]. They help when threads *wait*: for the network, a disk or a subprocess. The unit [free-threading](../free-threading/) covers builds without a GIL.

## Worked examples

### Forcing a race

A `Barrier` makes threads wait for each other. Put it into the window, between the read and the write, and the bad case happens every time:

```python verified
import threading

both_have_read = threading.Barrier(2)


class Tickets:
    left = 1


def buy(tickets: Tickets, sold: list[str], name: str) -> None:
    if tickets.left > 0:  # check
        both_have_read.wait()  # the bad moment, on purpose
        tickets.left -= 1  # act
        sold.append(name)


tickets, sold = Tickets(), list[str]()
threads = [threading.Thread(target=buy, args=(tickets, sold, name)) for name in ("ada", "bo")]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()

assert sorted(sold) == ["ada", "bo"]  # one ticket, sold twice
assert tickets.left == -1
```

This pattern is called *check-then-act*. Its relatives are "read, change, write" and "if it is not in the dictionary, create it". All of them need one lock around the check *and* the act:

```python verified
import threading


class Tickets:
    def __init__(self, left: int) -> None:
        self._left = left
        self._lock = threading.Lock()

    def buy(self) -> bool:
        with self._lock:
            if self._left == 0:
                return False
            self._left -= 1
            return True


tickets, results = Tickets(3), list[bool]()
threads = [threading.Thread(target=lambda: results.append(tickets.buy())) for _ in range(8)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
assert results.count(True) == 3
```

Note that `buy()` answers the question "did I get one?" itself. An API with separate `is_available()` and `take()` methods cannot be used safely, however many locks it has inside.

### Fails: two locks in two orders

One thread reloads the configuration and logs about it. Another one rotates the log and reads the configuration. Each takes two locks.

```python verified
import threading

config_lock, log_lock = threading.Lock(), threading.Lock()
both_hold_one = threading.Barrier(2)
stuck: list[str] = []


def reload_config() -> None:
    with config_lock:
        both_hold_one.wait()
        if not log_lock.acquire(timeout=0.1):  # a plain "with log_lock" would wait forever
            stuck.append("reload needs log_lock")


def rotate_log() -> None:
    with log_lock:
        both_hold_one.wait()
        if not config_lock.acquire(timeout=0.3):
            stuck.append("rotate needs config_lock")
        else:
            config_lock.release()


threads = [threading.Thread(target=job) for job in (reload_config, rotate_log)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
assert stuck == ["reload needs log_lock"]
```

Each thread holds what the other one needs. Without the timeouts, both would wait forever. The timeouts only make the example end; they do not repair it, because one of the jobs was not done.

The repair is a rule that makes the circle impossible: **give all locks one order, and take them only in that order.** Here, `config_lock` always comes before `log_lock`, so `rotate_log` must take `config_lock` first even though it needs it later. If the locks belong to objects of the same kind, you need something to sort them by.

Often there is a better answer: hold only one lock at a time. Copy what you need under the first lock, release it, then take the second.

### Reading a deadlock

A program that hangs without using the CPU is probably waiting for a lock. Ask it where. `faulthandler` prints the stack of every thread:

```python illustrative
import faulthandler

faulthandler.dump_traceback_later(5, exit=True)  # near the start of the program
```

If the program is still running after 5 seconds, it prints something like this and exits (shortened, with the lock order from the example above):

```text
Thread 0x00007798 [reload] (most recent call first):
  File "app.py", line 7 in reload_config
Thread 0x00007759 [python] (most recent call first):
  File "app.py", line 11 in rotate_log
```

Look up the two lines. Each names a lock that a thread waits for, and the lines above it in the source tell you which locks that thread already holds. For a program that is already running, call `faulthandler.register(signal.SIGUSR1)` at startup and send it that signal.

### Results from another thread

An error in a plain `Thread` is printed and then lost. A `Future` carries a result or an error to whoever asks. `ThreadPoolExecutor.submit` gives you one, and you can also fill one in by hand. Every thread that calls `result()` waits until it is filled, and then gets the same value or the same error:

```python verified
import threading
from concurrent.futures import Future

answer: Future[int] = Future()
seen: list[int] = []
threads = [threading.Thread(target=lambda: seen.append(answer.result())) for _ in range(3)]
for thread in threads:
    thread.start()
assert seen == []
answer.set_result(42)
for thread in threads:
    thread.join()
assert seen == [42, 42, 42]
```

If you promise a `Future` to other threads, fill it on *every* path, also when the work fails. Otherwise they wait forever.

## Edge cases

- **A `Lock` does not know its owner.** A thread that takes the same `Lock` twice waits for itself. That happens when a method that holds the lock calls another method that takes it, or when the "two" objects you lock are one and the same.
- **`RLock` lets the owner in again.** It cures only that one problem. It does nothing about two threads that take two locks in opposite orders.
- **Never call unknown code while you hold a lock.** A callback may be slow, may raise, or may call you back. Take what you need, release the lock, then call.
- **Errors.** `with lock:` releases the lock when the block raises, but it does not undo half a change. Check and compute first, change last.
- **Immutable snapshots.** Readers can work without a lock if they read *one* reference to an object that never changes. Replacing a reference never shows a half-written object (CPython) [claim:cpython.threads.single-operations-are-whole]. Two reads can give two different objects, so read once and keep it in a local variable. Two references cannot be replaced together: put them into one object.
- **Writers still need a lock** if the new state depends on the old one.
- **Containers.** Single operations such as `list.append` or `dict[key] = value` do not corrupt the container (CPython) [claim:cpython.threads.single-operations-are-whole]. Combinations such as "check the length, then pop" are races like any other.

## When not to use it

- **To hand work over:** use `queue.Queue`. One thread owns the data at a time, so there is nothing to lock.
- **To wait for something to happen:** use `Event` or `Condition`, not a loop that sleeps and looks.
- **To compute faster:** use [processes](../processes/) on a build with a GIL.
- **For thousands of waiting connections:** use [asyncio](../asyncio-lifetimes/). It changes tasks only at `await`, which makes many races impossible.
- **When you can avoid sharing:** give each thread its own data and combine the results at the end. The best lock is the one you do not need.

## Sources

- [threading](https://docs.python.org/3/library/threading.html): `Lock`, `RLock`, `Barrier`, `Condition`
- [faulthandler](https://docs.python.org/3/library/faulthandler.html)
- [concurrent.futures.Future](https://docs.python.org/3/library/concurrent.futures.html#future-objects)
- [What kinds of global value mutation are thread-safe?](https://docs.python.org/3/faq/library.html#what-kinds-of-global-value-mutation-are-thread-safe)
