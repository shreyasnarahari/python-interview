# Native optimization options

**Category: native interfaces and performance engineering.** A foreign-function interface lets Python call a library without writing an extension module. Explicit types matter: they define the conversion and the native ABI contract.

```python verified
import ctypes

strlen = ctypes.CDLL(None).strlen
strlen.argtypes = [ctypes.c_char_p]
strlen.restype = ctypes.c_size_t

assert strlen(b"python") == 6
assert len(b"a\0b") == 3
assert strlen(b"a\0b") == 1
```

`c_char_p` is appropriate for a NUL-terminated C string, not arbitrary binary data. The embedded-NUL example is not Python losing data: Python still owns a three-byte object, while `strlen` implements a different contract. Binary-safe native APIs need an explicit pointer and length, with ownership and lifetime rules documented.

A native call is not automatically faster than Python. `len(bytes)` is already implemented in C and has no conversion or foreign-call setup beyond the normal built-in call. Moving a tiny operation through `ctypes` often adds overhead. Native code is most promising when one crossing performs substantial work, such as a numerical kernel over a large contiguous buffer.

Consider options in this order:

1. Improve algorithmic complexity and remove unnecessary work.
2. Use standard built-ins or a well-maintained library whose native implementation matches the workload.
3. Move a measured, coarse-grained hot region behind a native interface.
4. Accept extension-build, packaging, debugging, and maintenance costs only when measurements justify them.

`ctypes` is convenient for existing shared libraries; the Python/C API offers tighter integration but requires explicit reference and error management. Cython and other compilers add another toolchain and do not remove the need to understand Python object semantics. Whether a call releases the GIL, and whether that helps under free-threaded Python, depends on the specific interface and interpreter version. Verify rather than generalize.

The lab deliberately exposes semantic mismatch at the boundary. A production wrapper should also choose how to load the library portably, validate inputs, convert native errors, and keep owner objects alive for as long as native pointers can be used.
