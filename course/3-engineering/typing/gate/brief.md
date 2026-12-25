# Gate: give a plugin API its types

The starter contains a small plugin API. It works, it is tested, and it has not a single annotation. Users of the API get no help from their editor, and mistakes show up at run time.

Add the types. The behavior must not change, but you may add what the types need, such as protocols, overloads and a changed check. A strict checker must accept your file without `Any`, `cast()` and `# type: ignore`, and it must know the following about code that uses the API:

1. **Loaders.** A loader is any object with a method `load(self, data, /)`. No base class is needed. Name the protocol `Loader[S, T]`: it takes an `S` and returns a `T`. A loader that accepts *more* than needed, or returns something *more specific*, fits wherever a loader is expected. The opposite does not.
2. **`apply(loader, data)`.** For one piece of data the result is one `T`. For a `list` of data it is a `list[T]`. Data that the loader does not take is an error.
3. **`is_batch(data)`.** After `if is_batch(data):`, the checker knows in *both* branches what `data` is.
4. **`first_result(loaders, data)`.** It accepts a list, a tuple or any other sequence of loaders, also a `list` of one concrete loader class. The result is a `T`.
5. **`Host.provide(slot, value)`** accepts only a value that fits the slot: for a `Slot[int]`, an `int`.
6. **`Host.get(slot)`** returns the type of the slot. `Host.get(slot, default)` returns that type or the type of the default. So `get(slot, None)` may be `None`, and `get(slot, 0)` for a `Slot[int]` is an `int`.

`typing.TypeIs` exists from Python 3.13 on. For 3.12, import it from `typing_extensions`, and let `sys.version_info` decide.

Afterwards, answer for yourself: which of the six points could a test at run time have checked, and what did the types cost you in readability?
