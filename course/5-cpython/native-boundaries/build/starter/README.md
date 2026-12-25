# An index of lines

To jump to line 4,000,000 of a file, you need to know where it begins. Write a C extension that finds out, in `line_starts.c`:

```python illustrative
from line_starts import line_starts

assert line_starts(b"one\ntwo\n") == [0, 4]
```

`line_starts(data, separator=b"\n", /)` returns a list with the position at which each line begins. A line begins at 0, unless there is no data, and after every separator, unless nothing follows it.

1. **Data.** Anything that offers its bytes in one piece through the buffer protocol: `bytes`, `bytearray`, `mmap`, a `memoryview`. Zeros in it are ordinary bytes. Do not copy the data. Other types raise `TypeError`, and a view with gaps raises `BufferError`.
2. **Separator.** A `bytes` object with exactly one byte. Otherwise, raise `ValueError`.
3. **The GIL.** While you search, other threads can run. So during this time, you must not touch any Python object. And another thread may change the bytes, though not their number: whatever you find, never write or read outside your own memory.
4. **Errors.** Every call that creates something can fail. If one does, raise `MemoryError`, and leave nothing behind.
5. **Ownership.** After the call, successful or not, the data is free again: a `bytearray` can change its size. No memory and no reference is lost, however often the function is called.
6. **Free-threading.** The module declares that it can run without the GIL, so that importing it does not switch the GIL on. The slot for this exists from Python 3.13 on, and the module has to compile for 3.12, too.

The file must compile without warnings (`-Wall -Wextra`). The contract compiles it for you with `cc`. To try it yourself:

```bash
cc -shared -fPIC -Wall -Wextra $(python3-config --includes) line_starts.c \
   -o line_starts$(python3-config --extension-suffix)
```
