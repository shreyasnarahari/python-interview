# Execution and source

After this unit you can follow one line of Python down to the C code that runs it, for a version that you name, and support what you say with something that runs.

You need [attribute-lookup](../../2-object-model/attribute-lookup/) first. Nearly everything here is about CPython, the usual implementation, and not about the language. An ID in brackets marks a statement that CI tests on every version.

## The model

Before a line runs, it changes its form four times:

1. **Tokens.** The text is cut into names, numbers and signs.
2. **A tree.** The parser finds out what belongs together. After this step, `a + b * c` has one meaning.
3. **A code object.** The compiler turns the tree into instructions for a simple machine, called *bytecode*, and collects the names and constants that they use. A code object never changes. All functions made by the same `def` share one.
4. **A frame.** Every call gets a new one. It holds what changes: the local variables, in numbered slots, and the position in the bytecode.

Then a loop in C reads one instruction after the other and does what it says.

```python verified
import ast
import io
import tokenize

line = "total = price * 2"
tokens = [item.string for item in tokenize.generate_tokens(io.StringIO(line).readline)]
assert tokens[:5] == ["total", "=", "price", "*", "2"]

tree = ast.parse(line).body[0]
assert isinstance(tree, ast.Assign) and isinstance(tree.value, ast.BinOp)

code = compile(line, "<example>", "exec")
assert code.co_names == ("price", "total")

scope = {"price": 21}
exec(code, scope)  # only now does anything look for "price"
assert scope["total"] == 42
```

Two consequences are worth remembering. Names are looked up while the code runs, so a misspelled one is no error until then. And a code object is a constant of the code around it: that is how you find the code of an inner function before the function exists.

## Where the model stops

**Instructions change while they run.** The compiler writes a general instruction for `+`. After a few calls, the interpreter has seen what kind of values arrive there and replaces it by a special one that is faster, for example for two integers [claim:cpython.specialization.add]. If other values arrive later, the special instruction notices, does it the general way, and may be replaced again. `dis` shows the general instructions unless you ask for the *adaptive* ones. So "the bytecode of this function" depends on its history.

**Instructions belong to a version.** `return x` reads its variable with another instruction than it did two versions ago [claim:cpython.bytecode.return-local]. Never let a program or a test depend on such a name.

**A frame object is only a view.** Most calls never have a frame that Python code can see. One is made when somebody asks: `sys._getframe()`, a debugger, or a traceback. From then on it can live longer than the call, together with all its variables. From 3.13 on, it is also a way in: writing to `frame.f_locals` changes the local variable of a running function, which it did not do before [claim:cpython.frames.write-through].

## Worked examples

### From `+` to C

Which C code runs for `left + right`? Begin with something you can observe:

```python verified
import dis


def add(left: int, right: int) -> int:
    return left + right


def instructions() -> list[str]:
    found = dis.get_instructions(add, adaptive=True)
    return [item.opname for item in found if item.opname.startswith("BINARY_OP")]


before = instructions()
for _ in range(100):
    add(1, 2)
assert (before, instructions()) == (["BINARY_OP"], ["BINARY_OP_ADD_INT"])
```

The names lead to the source. Always open the files of a release, such as [`v3.15.3`](https://github.com/python/cpython/tree/v3.15.3), because `main` is different tomorrow.

1. [`Python/bytecodes.c`](https://github.com/python/cpython/blob/v3.15.3/Python/bytecodes.c) defines every instruction. Search for `BINARY_OP_ADD_INT`. You find a `macro` made of small steps: two *guards*, which check that both values are integers, and one that adds them. If a guard fails, the general instruction takes over.
2. In the same file, `BINARY_OP` begins with a part that counts down, and then calls `_Py_Specialize_BinaryOp`.
3. That function is in [`Python/specialize.c`](https://github.com/python/cpython/blob/v3.15.3/Python/specialize.c). It looks at the types of both values and chooses the replacement.

The last step is to check that you are right. Predict something that you have not seen yet, for example what happens with two strings, or with a subclass of `int`, and run it. A reading that predicts nothing is only a guess.

### Counting without paying

`sys.monitoring` reports events to a tool: a function starts, a line begins, a value is yielded. The older `sys.settrace` calls your code for every function in the program. Here you can ask for the events of a single code object, and everything else keeps its full speed:

```python verified
import sys

monitoring = sys.monitoring
EVENTS = monitoring.events


def area(width: int, height: int) -> int:
    return width * height


names: list[str] = []
TOOL = 4
monitoring.use_tool_id(TOOL, "example")
monitoring.register_callback(TOOL, EVENTS.PY_START, lambda code, _: names.append(code.co_name))
monitoring.set_local_events(TOOL, area.__code__, EVENTS.PY_START)
area(2, 3)
abs(-1)
area(4, 5)
monitoring.set_local_events(TOOL, area.__code__, EVENTS.NO_EVENTS)
monitoring.free_tool_id(TOOL)
assert names == ["area", "area"]
```

A tool needs one of six IDs, and other tools may have some of them. The events of the code object are switched off by hand, because giving back the ID does not do it [claim:cpython.monitoring.events-outlive-the-id]. Whoever got this ID next would receive events that they had never asked for.

### Fails: the observer that breaks the program

```python verified
import sys

monitoring = sys.monitoring
durations = {"load": 0}


def count(code: object, offset: int) -> None:
    durations[code.co_name] += 1


def save() -> str:
    return "saved"


monitoring.use_tool_id(4, "example")
monitoring.register_callback(4, monitoring.events.PY_START, count)
monitoring.set_local_events(4, save.__code__, monitoring.events.PY_START)
try:
    result = save()
except KeyError as error:
    result = f"KeyError: {error}"
finally:
    monitoring.set_local_events(4, save.__code__, 0)
    monitoring.free_tool_id(4)
assert result == "KeyError: 'save'"
```

`save()` cannot raise a `KeyError`. The callback did, because nobody had prepared an entry for this name. A callback runs *inside* the program that it watches, in the thread that caused the event, and its errors go to the watched code. So keep callbacks small, let them only write things down, and do everything else afterwards.

### Who keeps this alive?

A frame refers to its variables and to the frame that called it. Keep one, and you keep all of them:

```python verified
import sys
import weakref
from types import FrameType


class Table:
    pass


kept: list[FrameType] = []
tables: list[weakref.ref[Table]] = []


def note_the_caller() -> None:
    kept.append(sys._getframe(1))


def load() -> None:
    table = Table()
    tables.append(weakref.ref(table))
    note_the_caller()


load()
assert tables[0]() is not None  # load() has ended, but its frame has not
kept.clear()
assert tables[0]() is None
```

The same happens wherever frames are stored without being mentioned: in tracebacks, and so in exceptions, in debuggers, in suspended generators. If you want to write down where something happened, store the file, the line and the name of the function, not the frame.

## Reading map

Where to begin when you have a question. All paths exist at the tag `v3.15.3`.

| Question | Where to begin |
|---|---|
| What does an instruction do? | `Python/bytecodes.c`, `Python/specialize.c`, `InternalDocs/interpreter.md` |
| How do frames work? | `InternalDocs/frames.md`, `Python/ceval.c` |
| What does an operation of a type do? | the slots of the type, in `Objects/object.c` and `Objects/typeobject.c` |
| Dictionaries and lists | `Objects/dictobject.c`, `Objects/listobject.c` |
| Garbage collection | `InternalDocs/garbage_collector.md`, `Python/gc.c`, `Python/gc_free_threading.c` |
| The GIL | `Python/ceval_gil.c` |
| Task groups | `Lib/asyncio/taskgroups.py`, `Modules/_asynciomodule.c` |

Two hints for reading. Every built-in type has a table of *slots*, such as `tp_getattro` for `obj.name` and `sq_length` for `len(obj)`: find the slot, and you have found the function. And a function called `list_append_impl` is what `list.append` runs; `impl` functions follow the signature that you know from Python.

## Edge cases

- **A generator** starts once. Each `next()` after that *resumes* it, which is a different event. Calling the function without iterating starts nothing.
- **A line is not an instruction.** A `for` line has two places that report a line event, one for the start and one for the next round. Returning `sys.monitoring.DISABLE` from a callback switches off only the place that has just reported [claim:cpython.monitoring.places-not-lines].
- **Names of code objects.** `co_name` is short; `co_qualname` tells `Shop.save` from `File.save` and shows in which function an inner one was defined.
- **Exact types.** Special instructions are for the built-in types themselves, not for subclasses, which may have changed the operation.
- **Threads.** `sys.settrace` watches one thread. `sys.monitoring` reports events from all threads, so two callbacks can run at the same time on a free-threaded build.

## When not to use it

- **To find out what is slow.** Bytecode shows what is done, not how long it takes. Use a profiler, as in the unit `performance-investigation`.
- **To decide between two spellings.** "Fewer instructions" is not "faster". Measure, or choose the one that is easier to read.
- **`sys._getframe()` in ordinary code.** A function that behaves differently depending on its caller surprises everybody. Pass an argument.
- **Your own coverage tool.** `coverage` uses the same events and has solved the hard parts. Write a tool only for a question that no existing one answers.
- **Source as a promise.** What you read in C is true for one release. If your program needs it, find the sentence in the documentation that guarantees it.

## Sources

- [dis](https://docs.python.org/3/library/dis.html) and [sys.monitoring](https://docs.python.org/3/library/sys.monitoring.html)
- [PEP 659: Specializing Adaptive Interpreter](https://peps.python.org/pep-0659/), [PEP 667: Consistent views of namespaces](https://peps.python.org/pep-0667/), [PEP 669: Low impact monitoring](https://peps.python.org/pep-0669/)
- [The bytecode interpreter](https://github.com/python/cpython/blob/v3.15.3/InternalDocs/interpreter.md) and [Frames](https://github.com/python/cpython/blob/v3.15.3/InternalDocs/frames.md), written by the developers for developers
