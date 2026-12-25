# Native boundaries

After this unit you can decide whether native code is worth its price, write a small C extension that owns its memory correctly, and prove that it does.

You need [memory-and-gc](../memory-and-gc/), [performance-investigation](../performance-investigation/) and [free-threading](../../4-concurrency/free-threading/), a C compiler, and enough C to read a loop with pointers. Nearly everything here is about CPython and its C API. An ID in brackets marks a statement that CI tests on every version.

## The model

Python code and C code live in one process and share one memory, but they follow different rules. In Python, somebody counts references for you, checks every index, and turns every mistake into an exception. In C, you do. **The boundary is the place where one set of rules ends and the other begins**, and nearly all bugs of native extensions are there.

Three questions decide about every line at the boundary:

1. **Who owns this?** Every function of the C API says what it does with references. It returns a *new* one, which you have to give back with `Py_DECREF`, or a *borrowed* one, which you must not give back. A few functions *steal*: they take over the reference that you pass. Neither the compiler nor the names tell you. The documentation does, for each function.
2. **What if it fails?** Nearly every call can fail. It then returns `NULL` or `-1`, and has set an exception. You must notice, clean up what you own, and return `NULL` yourself.
3. **May I touch Python now?** Only a thread that is *attached* to the interpreter may use Python objects. On a normal build, that is the one that holds the GIL. For long work on plain memory, you can let go (`Py_BEGIN_ALLOW_THREADS`), and must not touch an object until you are back.

There are also two prices. **Per call:** converting arguments, checking them, creating the result. **Per byte:** the work itself. Native code makes the second one small. The first one stays, or grows. So one call for a large piece of data can win a lot, and a million calls for tiny pieces can lose.

| | Price per call | Price per byte | What you have to publish |
|---|---|---|---|
| Python that uses C well: `bytes.translate`, `sum`, large integers | small | small | one wheel |
| `ctypes` | large | that of the library | the library for each platform |
| extension module | very small | that of your loop | a wheel for each platform and each ABI |

## Where the model stops

**Python is not the slow alternative.** Much of the standard library *is* native code, tested by millions. Before you write C, look for the function that already has your loop inside.

**"ABI" decides how many files you build.** An extension is compiled for one version of CPython, because the layout of objects differs [claim:cpython.abi.one-version]. If you restrict yourself to the *limited API*, one file works for a version and all later ones. Its tag is `abi3`. Free-threaded builds cannot use such a file. From 3.15 on, there is a second one for them, `abi3t`, which the normal build can load as well [claim:cpython.abi3t]. It needs a new way of describing the module. Until your build tool supports that, free-threaded builds need a wheel for each version.

**No declaration means "I need the GIL".** If an extension does not say that it can do without, a free-threaded interpreter prints a warning and switches the GIL on for the whole process [claim:cpython.extension.gil-by-default]. One old extension is enough to slow down everybody. The other way round, declaring it is a promise: two threads can be in your function at the same moment.

**A crash is the good case.** Reading one byte too far usually gives you a byte. A lost reference only costs memory. Such bugs sit there for years. You need tools that make them visible.

## Worked examples

### Calling C without writing any

`ctypes` loads a shared library and calls it. You describe the types, because the library cannot:

```python verified
import ctypes

strtol = ctypes.CDLL(None).strtol
strtol.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_char_p), ctypes.c_int]
strtol.restype = ctypes.c_long

text = b"ff cats"
rest = ctypes.c_char_p()
assert strtol(text, ctypes.byref(rest), 16) == 255
assert rest.value == b" cats"
```

`rest` points into the memory of `text`. If `text` goes, the pointer stays and points to nothing. No reference count protects you here. A `c_char_p` is a C string and ends at the first zero. For data that can contain zeros, pass a length, and read the result with `.raw` or `ctypes.string_at(pointer, length)`.

A function from `CDLL` runs without the GIL, so other threads can go on. One from `PyDLL` keeps it, which you need if the C code uses Python objects [claim:stdlib.ctypes.releases-the-gil].

### Fails: the result that was cut off

```python verified
import ctypes

strtol = ctypes.CDLL(None).strtol
wrong = strtol(b"4294967297", None, 10)  # nobody has described the types

strtol.restype = ctypes.c_long
right = strtol(b"4294967297", None, 10)
assert (wrong, right) == (1, 4_294_967_297)
```

Without `restype`, `ctypes` assumes a C `int` and keeps 32 of the 64 bits. There is no warning and no exception, only a wrong number. With a pointer as the result, the next line would crash, or not, depending on the address. Describe `argtypes` and `restype` for every function, also when it works without.

### The smallest complete extension

```python verified
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

SOURCE = """
#define PY_SSIZE_T_CLEAN
#include <Python.h>

static PyObject *
pair(PyObject *module, PyObject *item)
{
    PyObject *list = PyList_New(2);           /* new: ours */
    if (list == NULL) {
        return NULL;                          /* the exception is set already */
    }
    PyList_SET_ITEM(list, 0, Py_NewRef(item)); /* steals, so make a reference first */
    PyList_SET_ITEM(list, 1, Py_NewRef(item));
    return list;                              /* now it belongs to the caller */
}

static PyMethodDef methods[] = {
    {"pair", pair, METH_O, "Return a list with the item twice."},
    {NULL, NULL, 0, NULL},
};
static PyModuleDef_Slot slots[] = {
#if PY_VERSION_HEX >= 0x030d0000
    {Py_mod_gil, Py_MOD_GIL_NOT_USED},
#endif
    {0, NULL},
};
static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT, .m_name = "small", .m_methods = methods, .m_slots = slots,
};
PyMODINIT_FUNC PyInit_small(void) { return PyModuleDef_Init(&definition); }
"""
folder = Path(tempfile.mkdtemp())
(folder / "small.c").write_text(SOURCE, encoding="utf-8")
target = folder / f"small{sysconfig.get_config_var('EXT_SUFFIX')}"
include = f"-I{sysconfig.get_path('include')}"
subprocess.run(["cc", "-shared", "-fPIC", include, folder / "small.c", "-o", target], check=True)

sys.path.insert(0, str(folder))
import small

item = object()
before = sys.getrefcount(item)
assert small.pair(item) == [item, item]
assert sys.getrefcount(item) == before  # the list has given back its two references
```

`PyList_SET_ITEM` steals the reference that it gets, and `item` is only borrowed from the caller. Without `Py_NewRef`, the list would later give back two references that nobody had taken. The object would be freed while others still use it.

The last line is the simplest test for ownership: call, let the result go, and compare the count.

### Finding what does not crash

- **Repeat.** Call the function a thousand times, on success and on every kind of error. `sys.getallocatedblocks()` must not grow, nor the memory of the process, which also shows what you got from `malloc`. Use large numbers in such a test: small ones exist only once, so losing a reference to them changes nothing you could see [claim:cpython.small-integers].
- **Let everything fail.** Replace the allocating functions by ones that fail at the first call, then at the second, and so on. Each time, `MemoryError` must arrive and nothing may be left. The contracts of this unit do that.
- **Use the sanitizer.** Compiled with `-fsanitize=address`, your code stops at the first access outside its memory and prints the line. On Linux: `LD_PRELOAD=$(cc -print-file-name=libasan.so) PYTHONMALLOC=malloc python ...`, with `ASAN_OPTIONS=detect_leaks=0`.
- **Compile with `-Wall -Wextra`**, and treat warnings as errors.

### Publishing it

Your users do not have a compiler. `cibuildwheel`, from the ecosystem, builds and tests a wheel for each combination, usually in CI:

```toml
[tool.cibuildwheel]
build = ["cp312-*", "cp313-*", "cp314-*", "cp314t-*"]
test-command = "python -m unittest discover -s {project}/tests"
```

Run `uvx cibuildwheel --platform linux` to try it; it needs Docker. Each line in such a table is something to build, to test and to repair for as long as the package lives. That is the largest price of native code, and no benchmark shows it.

## Edge cases

- **One way out.** A function that owns three things and has five places where it can fail needs a single exit that gives everything back. In C, that is what `goto` is for.
- **Borrow buffers, and give them back.** `y*` in `PyArg_ParseTuple` accepts `bytes`, `bytearray` and views. Until `PyBuffer_Release`, a `bytearray` cannot change its size. That includes every error path after it.
- **Others can write into your buffer.** Without the GIL, or on a free-threaded build, the *content* of a `bytearray` can change while you read it. Never decide how much memory you need in one pass and rely on it in a second one.
- **`NULL` can mean two things.** `PyIter_Next` returns it at the end and after an error; ask `PyErr_Occurred()`. `PyDict_GetItem` hides errors; use `PyDict_GetItemWithError`, or `PyDict_GetItemRef` from 3.13 on [claim:cpython.capi.dict-get-item-ref].
- **Exactly one of two.** Return a result, or `NULL` with an exception set. Both or neither gives a `SystemError`, sometimes far away.
- **Global variables in C** are shared by all interpreters of a process. Keep state in the module.

## When not to use it

- **When you have not measured.** See `performance-investigation`. If the function has 10 % of the time, native code can save 10 % at most.
- **When the calls are small and many.** Move the loop to the other side of the boundary, or stay in Python.
- **When somebody has done it.** NumPy, `orjson` and others have paid the price already.
- **C for new, larger extensions.** Rust with PyO3 checks ownership at compile time, and Cython writes the reference counting for you. C shows you what they do, which is why it is used here. For real projects, prefer a language that finds these bugs for you.

## Sources

- [Extending Python with C](https://docs.python.org/3/extending/extending.html), in particular "Ownership Rules", and the [C API reference](https://docs.python.org/3/c-api/index.html)
- [C API and ABI stability](https://docs.python.org/3/c-api/stable.html), [Migrating to abi3t](https://docs.python.org/3.15/howto/abi3t-migration.html), [PEP 803](https://peps.python.org/pep-0803/)
- [C API extension support for free threading](https://docs.python.org/3/howto/free-threading-extensions.html)
- [ctypes](https://docs.python.org/3/library/ctypes.html), [cibuildwheel](https://cibuildwheel.pypa.io/)
