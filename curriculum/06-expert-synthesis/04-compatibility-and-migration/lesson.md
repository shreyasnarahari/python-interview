# Compatibility and migration

**Category: Python API evolution and release engineering.** A compatibility shim translates an old call contract into the new implementation. It should preserve behavior, warn with an actionable replacement, and avoid duplicating business logic.

```python verified
import warnings

def old_api() -> int:
    warnings.warn("use new_api()", DeprecationWarning, stacklevel=2)
    return 42

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    assert old_api() == 42
assert len(caught) == 1
assert caught[0].category is DeprecationWarning
```

`stacklevel=2` attributes the warning to the caller rather than the shim. `DeprecationWarning` is appropriate for developers using a library API, but warning filters can hide it; tests and migration documentation must not assume every end user saw it. Use `FutureWarning` when the intended audience and project policy call for a user-visible behavior-change warning.

Annotations do not validate runtime input. The modern `User` value object checks its identifier, display name, and Boolean state explicitly. In particular, `bool` is a subclass of `int`, so an exact type check is useful when `True` is not a meaningful user ID. The deprecated `make_user` adapter validates the old `id:display_name` format and old `0`/`1` flag before constructing `User`.

A version-aware migration note records facts from **your** project: the release that introduced the new API, the release that deprecated the old path, which supported releases still contain the shim, and the policy governing removal. Port internal callers, test both paths during the support window, and remove the shim only when that policy permits. Do not invent upstream support windows or claim compatibility with interpreters and dependencies that were not tested.

Prefer feature detection when the question is whether an optional capability exists. Prefer a version check when a bug fix or behavior difference is tied to a release even though the same attribute exists. Every branch needs a reason and coverage in the supported test matrix.

```python illustrative
import sys

feature = getattr(some_module, "optional_feature", None)
if callable(feature):
    result = feature()

if sys.version_info >= (3, 13):
    pass  # Use only for a documented version-specific behavior difference.
```

For installed distributions, `importlib.metadata.version` obtains a version string and `packaging.version.parse` performs robust version comparisons; `packaging` is a separate dependency, not part of the standard library. Avoid lexicographic string comparisons such as `"3.10" < "3.9"`. Feature detection is not automatically superior: silently falling back after a broken partial implementation can be worse than an explicit version requirement.
