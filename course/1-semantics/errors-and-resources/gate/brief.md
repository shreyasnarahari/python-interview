# Gate: clean up everything, and lose no error

Nested `with` statements are fine if you know in advance what has to be cleaned up. Sometimes the number of resources depends on the input, or cleaning up is a function call. And if several cleanups fail, Python shows you the last error; the others are hidden in its context.

Write the class `Scope`:

```python illustrative
with Scope() as scope:
    database = scope.enter(open_database())  # a context manager; returns what "as" would get
    scope.defer(folder.remove, "old")  # a function to call at the end
```

What must hold:

1. At the end of the block, all cleanups run, in the **reverse order** of their registration, whatever happens in between. A cleanup may register further ones; they run, too.
2. If `__enter__` of a manager raises, its `__exit__` is not called. The error appears in the block like any other.
3. The scope collects the **pending errors**: first the one from the block, if there is one, then those of the cleanups in the order in which they happen. An error in a cleanup does not keep the others from running. That holds for every kind of error, also `KeyboardInterrupt`.
4. If one error is pending at the end, exactly this object is raised. If there are several, an `ExceptionGroup` with all of them is raised, or a `BaseExceptionGroup` if one of them is not an `Exception`. The group is not nested.
5. `__exit__` of a manager gets what would be raised if the scope ended now: nothing, the one pending error, or a group. Its three arguments fit together, as in a `with` statement.
6. If such an `__exit__` returns something true, all errors that are pending at this moment are dealt with, and forgotten. What a deferred function returns means nothing.
7. If a manager raises the very error that it was given, that is not another error.
8. If nothing is pending at the end, the program goes on after the block.

Afterwards, answer for yourself: `contextlib.ExitStack` does nearly the same. What does it do with two errors in cleanups, and when would you prefer that?
