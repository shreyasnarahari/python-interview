# Gate: is native code worth it?

A chat server spends most of its time in `mask_slowly()`; `starter/workload.py` has this function and the part of the server that calls it. Three colleagues want to rewrite it: one in better Python, one in C with `ctypes`, one as an extension module. Build all three, measure them, and recommend one. Do not change `workload.py`.

## The code

Each version is `mask(data, key)` for two `bytes` objects. It returns `bytes` of the same length as `data`, in which byte *n* is combined with byte *n % 4* of the key by exclusive or. A key that does not have 4 bytes raises `ValueError`.

- `mask_python.py` has `mask`, without native code and without other packages. Try to make it as fast as you can: the others have to beat this one, not the slow one.
- `mask_native.c` is an extension module `mask_native` with the function `mask`. The same file also has a plain C function that knows nothing about Python: `void mask_bytes(const char *data, size_t length, const char *key, char *result)`.
- `mask_ctypes.py` has `load(library)`. It takes the path of a shared library that contains `mask_bytes`, and returns a function `mask`.

The rules of the build task hold here, too: no memory outside of your own, no lost references, every allocation can fail, and the module declares that it needs no GIL.

## The costs

Put raw samples for all three into `costs.json`, in the format of a [measurement](../../../../docs/performance-reports.md#a-measurement). The names of the samples are the version and the number of bytes: `python 16`, `ctypes 1048576`, `c 16`. Measure each version with at least two sizes, the largest at least 1,000 times the smallest. A sample is the time for *one* call; repeat short calls and divide.

A model with two numbers is enough: time = per call + per byte × length. Work them out from the medians for the smallest and the largest size, and write them into `report.toml`, in nanoseconds:

```toml
[costs.python]
per_call_ns = 0.0
per_byte_ns = 0.0
```

The same for `[costs.ctypes]` and `[costs.c]`.

## The report

`report.toml` is a complete performance report about `serve()`. At least two hypotheses are rejected, each with its own measurement. Compare the native versions with your best Python version. It has two more parts:

```toml
[wheels]            # how many files you would have to build and publish for each version
python = 0
ctypes = 0
c = 0               # one for each version of Python
c_stable = 0        # with the stable ABIs, wherever they can be used

[recommendation]
use = "python"      # or "ctypes" or "c"
because = "At least 25 words, with the cost of building and publishing."
```

For `[wheels]`, your users have CPython 3.12, 3.13, 3.14 and 3.15, and also the free-threaded builds of 3.14 and 3.15. Each of these runs on Linux, macOS and Windows, on one kind of processor. Count the smallest number of wheels with which nobody has to compile anything. You may recommend a native version only if your data confirms that it is an improvement.

Afterwards, answer for yourself: at how many bytes per message would you decide differently?
