# Two bugs that users see, and some that they do not

`tally.c` counts how often each item occurs in an iterable, like `collections.Counter`:

```python illustrative
from tally import tally

assert tally("abca") == {"a": 2, "b": 1, "c": 1}
```

It was written in an afternoon, and it is fast. Two reports have arrived:

- "Our server needs 200 MB more every day. It calls `tally` for each request."
- "`tally(None)` does not raise an error. The whole process is gone, without a traceback."

Repair `tally.c`. What must hold:

1. Results are the same as now for everything that works now. Items can be any hashable objects. They are compared as in a `dict`.
2. An object that is not iterable raises `TypeError`, and so does an item that is not hashable. An error that the iterable raises comes through as it is. Never return a result while an error is set.
3. No reference is lost, whether the call succeeds or fails. None is given back that you do not own.
4. Every call that creates something can fail. Then `MemoryError` comes through.

Find out before you repair:

- `sys.getrefcount(item)` before and after a call shows whether somebody has kept the item.
- `sys.getallocatedblocks()` before and after a thousand calls shows whether anything stays.
- `python -X faulthandler` prints where a crash has happened. `cc -g` gives a debugger the lines.
- The documentation says for every function whether it returns a *new* or a *borrowed* reference, and whether it *steals* one. Go through the file, and write it next to each call.
