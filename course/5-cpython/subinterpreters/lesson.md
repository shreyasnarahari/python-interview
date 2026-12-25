# Subinterpreters

After this unit you can choose between threads, processes and interpreters for a piece of work, and defend the choice with data.

You need [processes](../../4-concurrency/processes/), [free-threading](../../4-concurrency/free-threading/) and [performance-investigation](../performance-investigation/). An ID in brackets marks a statement that CI tests on every version. The feature needs Python 3.14 [claim:stdlib.interpreters.exist]. On older versions you can still do the exercises, with three ways instead of four, and use processes where this unit uses interpreters.

## The model

An interpreter is everything that Python code sees: the loaded modules, `sys.path`, `builtins`, all objects. Normally, a process has one. It can have several. Each one is like a fresh Python that has just started, but they live in the same process and share its memory at the lowest level.

So there are three ways to do several things at once, and they differ in what is shared:

| | Threads | Interpreters | Processes |
|---|---|---|---|
| Python objects | shared | separate | separate |
| Modules and their variables | shared | separate | separate |
| Memory of the process | shared | shared | separate |
| GIL, on a normal build | one for all | one for each | one for each |
| A crash in C code hits | all | all | one |

Two consequences follow. **Interpreters compute in parallel on a normal build,** because each has a GIL of its own [claim:cpython.interpreters.own-gil]. Threads do not. **And no race on Python objects is possible between them,** because no object is reachable from both sides. What you send is copied. That makes them safer than threads, and it is also their price.

There is one door in the wall: a `memoryview`. If you send one, the other side gets a view of the *same* bytes [claim:stdlib.interpreters.memoryview-shares-memory]. A table of 200 MB travels in no time. And with it, races are back.

```python verified
import sys

if sys.version_info >= (3, 14):
    from concurrent import interpreters

    other = interpreters.create()
    data, items = bytearray(b"abc"), [1, 2]
    other.prepare_main(view=memoryview(data), items=tuple(items))
    other.exec("view[0] = ord('Z'); total = sum(items); view.release()")
    assert data == b"Zbc"  # the same memory
    assert other.call(sum, [1, 2]) == 3  # the list was copied
    other.close()
```

## Where the model stops

**"Like a new Python" is meant literally.** The other interpreter imports every module again. That takes time and memory, once for each interpreter. Measured on 25 December 2026 with 3.15.3 on Linux x86-64: about 10 ms and 2.5 MB for an empty one. A pool of four needed 50 ms to start and stop; four processes needed 19 ms, and four threads less than 1 ms.

**It does not know what you did to `sys.path`.** A new interpreter begins with the path that the process was started with. If your program or your test tool has added folders later, imports fail over there. Set `PYTHONPATH`, or better, install your code.

**Functions travel in two ways.** One that uses only its arguments and built-in names is sent as code, even a `lambda`. One that uses a global name of its module, such as `time`, is sent as a *name*: the other side imports the module and looks it up there. So a small change to a function can decide whether it still works.

**Not every extension module joins in.** Modules in C have to declare that they support several interpreters. Those of the standard library do. Others raise `ImportError` in every interpreter but the first one. Check your dependencies before you decide.

**On a free-threaded build, the argument changes.** Threads compute in parallel there, start at once, and share everything. What remains in favor of interpreters is the isolation.

## Worked examples

### Fails: the counter that stays at zero

```python verified
import subprocess
import sys
import tempfile
from pathlib import Path

PROGRAM = """
import sys
from concurrent import futures

done = []

def work(number):
    done.append(number)
    return len(done)

if __name__ == "__main__":
    pools = [futures.ThreadPoolExecutor]
    if sys.version_info >= (3, 14):
        pools.append(futures.InterpreterPoolExecutor)
    for pool_class in pools:
        done.clear()
        with pool_class(1) as pool:
            print(max(pool.map(work, range(5))), len(done))
"""
folder = Path(tempfile.mkdtemp())
(folder / "program.py").write_text(PROGRAM, encoding="utf-8")
command = [sys.executable, "program.py"]
result = subprocess.run(command, cwd=folder, capture_output=True, text=True, check=True)
lines = result.stdout.splitlines()
assert lines[0] == "5 5"
if sys.version_info >= (3, 14):
    assert lines[1] == "5 0"
```

With threads, all five jobs append to our list. With an interpreter, `work` runs in a second copy of the module, which has a list of its own. That one has five entries, and ours has none. No error is raised. Whoever moves code from threads to interpreters, or to processes, has to look for every variable that is changed on the way. Let jobs *return* what they have found.

### Sending work to a pool

`InterpreterPoolExecutor` has the same methods as the pools for threads and processes. So you can try all three by changing one name:

```python illustrative
from concurrent.futures import InterpreterPoolExecutor

with InterpreterPoolExecutor(4) as pool:
    results = list(pool.map(render, reports))
```

If a job raises an exception, `result()` raises one of the same class here. Its cause is `ExecutionFailed`, which has the traceback of the other side as text. The original object cannot come over, because it belongs to another interpreter.

For more than single calls, `interpreters.create_queue()` gives you a queue between interpreters. It takes nearly everything that can be pickled. Locks, open files and generators cannot be sent.

### Reading one large table

The case in which interpreters shine: much data, only read, and work in pure Python.

```python verified
import sys


def count_zeros(part: memoryview) -> int:
    return sum(byte == 0 for byte in part)


if sys.version_info >= (3, 14):
    from concurrent.futures import InterpreterPoolExecutor

    table = memoryview(bytes(range(256)) * 40)
    half = len(table) // 2
    with InterpreterPoolExecutor(2) as pool:
        found = list(pool.map(count_zeros, [table[:half], table[half:]]))
    assert found == [20, 20]
```

With processes, each worker would get its part through a pipe. For 200 MB, that takes longer than the work itself. `multiprocessing.shared_memory` avoids it, but somebody has to create the block, fill it, and remove it at the end.

## Edge cases

- **Close what you create.** An interpreter that is still there at the end causes a warning. Pools close theirs; use `with`.
- **`is_shareable(x)`** answers for the outer object only. A tuple with a list inside says yes, and the list is copied all the same.
- **A view keeps its owner locked.** While another interpreter holds a view of a `bytearray`, it cannot change its size. Release views over there, too.
- **`__main__` is special.** The other interpreter has its own `__main__`. Put functions that you send into a module.
- **Ask about the GIL at the right moment.** `sys._is_gil_enabled()` tells you whether threads compute in parallel *now*. An old extension module may have switched the GIL on in a free-threaded build.
- **Small jobs.** Sending one costs about 150 microseconds, measured on the same machine and day. A process needed about 380, a thread 70. Send ranges, not single numbers.

## When not to use it

- **For waiting.** If the time goes to networks and disks, threads or `asyncio` do the same with less.
- **For isolation from crashes.** An error in C code ends the whole process, with all interpreters. Only processes protect you.
- **For code that you do not trust.** Interpreters are not a sandbox. All of them have the rights of the process.
- **When a loop is fast enough.** A pool costs milliseconds. Four jobs of a millisecond each are done before the pool is there.
- **In a library, without asking.** Whether several interpreters work depends on the whole program and all of its extension modules. Let the application decide.

## Sources

- [concurrent.interpreters](https://docs.python.org/3/library/concurrent.interpreters.html), [InterpreterPoolExecutor](https://docs.python.org/3/library/concurrent.futures.html#interpreterpoolexecutor)
- [PEP 684: A per-interpreter GIL](https://peps.python.org/pep-0684/), [PEP 734: Multiple interpreters in the standard library](https://peps.python.org/pep-0734/)
- [Isolating extension modules](https://docs.python.org/3/howto/isolating-extensions.html)
