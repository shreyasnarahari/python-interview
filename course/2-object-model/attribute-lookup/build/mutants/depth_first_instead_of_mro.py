# rejected by: test_the_nearest_class_wins
_MISSING = object()


def _in_mro(cls: type, name: str) -> object:
    if name in cls.__dict__:
        return cls.__dict__[name]
    for base in cls.__bases__:
        if (found := _in_mro(base, name)) is not _MISSING:
            return found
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
