"""Reference for attribute-lookup/build.

Special methods such as __get__ are looked up on the type of the attribute, never on the
attribute itself. That is why _in_mro() is used for them as well.

A good extension: if __get__ raises AttributeError, Python calls __getattr__ too. A property with
a bug inside can therefore look like a missing attribute.
"""

_MISSING = object()


def _in_mro(cls: type, name: str) -> object:
    for base in cls.__mro__:
        if name in base.__dict__:
            return base.__dict__[name]
    return _MISSING


def lookup(obj: object, name: str) -> object:
    """Reproduce default instance attribute lookup for objects that have a __dict__."""
    cls = type(obj)
    found = _in_mro(cls, name)
    getter = _MISSING if found is _MISSING else _in_mro(type(found), "__get__")
    is_data = found is not _MISSING and any(
        _in_mro(type(found), hook) is not _MISSING for hook in ("__set__", "__delete__")
    )
    if is_data and callable(getter):
        return getter(found, obj, cls)
    if name in obj.__dict__:
        return obj.__dict__[name]
    if callable(getter):
        return getter(found, obj, cls)
    if found is not _MISSING:
        return found
    hook = _in_mro(cls, "__getattr__")
    if callable(hook):
        return hook(obj, name)
    raise AttributeError(name)
