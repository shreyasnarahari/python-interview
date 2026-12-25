# Processes

After this unit you can split work into tasks of a sensible size, write workers that run under every start method, and say which piece of work failed when one does.

Statements describe the standard library unless they are marked otherwise. An ID in brackets marks a statement that depends on the Python version or on CPython; CI tests it on every version.

## The model

A process has its own memory and its own interpreter. That gives you two things: several processes run Python code at the same time, which threads cannot do on a build with a GIL (CPython) [claim:cpython.gil.one-thread-at-a-time], and a crash in one does not take down the others. The price is that nothing is shared. Everything that goes in or out is **pickled**, sent through a pipe, and rebuilt on the other side.

Three consequences explain most problems:

1. **A worker gets copies.** What it changes stays in the worker, unless it returns it.
2. **Functions travel by name.** Pickle does not send code. It sends "the function `convert` in the module `billing`", and the worker imports that. So a worker function must live at the top level of a module that the worker can import. Lambdas and functions inside functions cannot be sent.
3. **Every task has a fixed price**, however small it is.

`ProcessPoolExecutor` starts the workers, sends tasks to whichever is free, and gives you a `Future` for each one.

## Where the model stops

**How a worker is born decides what it knows.** The *start method* differs between platforms and versions:

| Method | A new worker is | It knows |
|---|---|---|
| `fork` | a copy of the parent | everything the parent had at that moment |
| `spawn` | a fresh interpreter | what it imports, and what you send |
| `forkserver` | a copy of a small, clean helper process | the same as `spawn` |

macOS and Windows use `spawn`. Linux used `fork` until 3.13 and uses `forkserver` from 3.14 on [claim:multiprocessing.start-method.default-on-linux]. Code that quietly relied on `fork` breaks with that upgrade, or on a colleague's Mac.

`fork` is also risky by itself. It copies memory, but only the one thread that called it. If another thread held a lock at that moment, the lock stays locked in the child forever. From 3.12, Python warns when a process with several threads forks [claim:multiprocessing.fork.warns-with-threads]. So the rule is: **write for `spawn`, and it works everywhere.**

**More processes are not automatically faster.** Measured on 25 December 2026 with 3.15.3 on Linux (8 CPUs, WSL2):

| What | Time |
|---|---|
| Start and stop a pool of 4, `fork` | 17 ms |
| The same with `forkserver` | 77 ms |
| The same with `spawn` | 126 ms |
| One tiny task, there and back | 0.24 ms |

In 0.24 ms, a plain loop squares and adds several thousand numbers. A task that squares *one* number is therefore thousands of times slower in a pool. Compute tasks must be large enough to pay for their trip.

## Worked examples

### Fails: a worker that nobody can import

```python verified
import pickle


def make_converter(rate: float):
    def convert(amount: float) -> float:
        return amount * rate

    return convert


try:
    pickle.dumps(make_converter(1.1))
except (AttributeError, pickle.PicklingError) as error:
    message = str(error)
else:
    raise AssertionError("a local function must not be picklable")
assert "make_converter.<locals>.convert" in message
```

The name `make_converter.<locals>.convert` leads nowhere: no import can reach it. Python 3.14 changed the type of this error from `AttributeError` to `PicklingError` [claim:pickle.local-function.error-type], so do not rely on the type.

Move the function to the top level, and turn what it captured into an argument. `functools.partial` does that without a new function, because it pickles the function by name and the arguments by value:

```python verified
import operator
import pickle
from functools import partial

double = pickle.loads(pickle.dumps(partial(operator.mul, 2)))
assert double(21) == 42
```

If all tasks need the same large object, sending it with every task is a waste. A pool can run an *initializer* once in each worker: `ProcessPoolExecutor(initializer=function, initargs=(...))`. Both the function and its arguments travel to the worker like everything else.

### A program that starts itself

Under `spawn` and `forkserver`, a worker imports your main module to find its functions. If that module starts the pool at the top level, the import would start another pool. Python stops that with a `RuntimeError` in the workers, and the pool may break or hang. Protect the start:

```python illustrative
def main() -> None:
    with ProcessPoolExecutor() as pool:
        ...


if __name__ == "__main__":
    main()
```

### Failures, seen from the parent

An error in a worker is pickled, sent back and raised by `future.result()`. The parent cannot see which input caused it, unless you keep track of that yourself. Executors behave the same for threads and processes, so this example uses threads:

```python verified
from concurrent.futures import ThreadPoolExecutor

orders = ["12", "7", "x", "30"]
with ThreadPoolExecutor(2) as pool:
    prices = {order: pool.submit(int, order) for order in orders}

report = {
    order: "failed" if price.exception() else f"costs {price.result()}"
    for order, price in prices.items()
}
assert report == {"12": "costs 12", "7": "costs 7", "x": "failed", "30": "costs 30"}
```

`pool.map(function, items)` is shorter and keeps the order, but its iterator raises the first error and is then finished. You lose the results behind it.

A worker can also die without an error, for example when the operating system kills it because it uses too much memory. Then *every* unfinished future fails with `BrokenProcessPool`, and the pool is unusable. The order of the futures tells you nothing about the guilty task. Restart the pool, and retry in smaller pieces if you need to find it.

### Numbers that stay where they are

`SharedMemory` is a block of bytes that several processes can open by name. Only the short name travels. A block has two different ends: `close()` says "this process is done with it", and `unlink()` says "delete it". Every process that opened the block closes it. Exactly one of them unlinks it, usually the one that created it.

```python verified
from array import array
from multiprocessing.shared_memory import SharedMemory

prices = array("d", [1.5, 2.5, 4.0])
owner = SharedMemory(create=True, size=len(prices) * prices.itemsize)
try:
    owner.buf[: owner.size] = memoryview(prices).cast("B")[: owner.size]

    reader = SharedMemory(name=owner.name)  # normally in another process
    view = reader.buf.cast("d")
    assert view[1] == 2.5
    try:
        reader.close()
    except BufferError as error:
        assert "exported pointers exist" in str(error)
    view.release()
    reader.close()
finally:
    owner.close()
    owner.unlink()

try:
    SharedMemory(name=owner.name)
except FileNotFoundError:
    pass
else:
    raise AssertionError("the block should be gone")
```

A `memoryview` that is still open keeps `close()` from working. Use `with` for views, so that they are released when an error occurs, too. If nobody unlinks the block, it stays in memory after your function has returned.

## Edge cases

- **Empty input.** Splitting nothing into parts gives no tasks, and a shared block cannot have size 0. Decide what the answer is before you start a pool.
- **More workers than items.** Some parts are empty. The sum of an empty part is 0; the maximum of one is an error.
- **Order.** Futures end in any order. If combining `a` and `b` differs from `b` and `a`, go through the futures in the order in which you submitted them.
- **Failing early.** `with ProcessPoolExecutor()` waits for *all* submitted tasks at the end of the block, also after an error. `pool.shutdown(cancel_futures=True)` drops the tasks that have not been handed out. A few are always on their way to the workers already.
- **Stopping a running task.** You cannot cancel a future that runs. `terminate_workers()` and `kill_workers()` exist from 3.14 [claim:concurrent.futures.terminate-workers]. Before that, a worker has to check for itself whether it should stop.
- **Too much at once.** `map` submits every item immediately. From 3.14, `buffersize` limits how many wait [claim:concurrent.futures.map-buffersize]. On older versions, submit in portions.
- **How many workers?** `os.cpu_count()` counts the machine. `os.process_cpu_count()`, from 3.13, counts what this process may use [claim:os.process-cpu-count]. In a container, neither may match the limit you pay for.

## When not to use it

- **For waiting:** threads or [asyncio](../asyncio-lifetimes/) wait just as well and share memory.
- **For small tasks:** put many of them into one task, or stay with the loop. Measure, as you do in the gate.
- **When the data is larger than the work:** pickling a gigabyte to add it up costs more than adding it up. Let workers read the data themselves, or share it.
- **For numbers in arrays:** NumPy does the loop in C and is often faster than any pool of Python loops (ecosystem).
- **On a free-threaded build:** threads can compute at the same time there. See [free-threading](../free-threading/).

## Sources

- [concurrent.futures: ProcessPoolExecutor](https://docs.python.org/3/library/concurrent.futures.html#processpoolexecutor)
- [multiprocessing: contexts and start methods](https://docs.python.org/3/library/multiprocessing.html#contexts-and-start-methods), and its programming guidelines
- [multiprocessing.shared_memory](https://docs.python.org/3/library/multiprocessing.shared_memory.html)
- [What can be pickled and unpickled?](https://docs.python.org/3/library/pickle.html#what-can-be-pickled-and-unpickled)
