# rejected by: test_hooks_on_the_attribute_itself_do_not_count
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
    own = found.__dict__ if type(found).__dict__.get("__dict__") else {}
    getter = own.get("__get__", getter)
    is_data = found is not _MISSING and any(
        _in_mro(type(found), hook) is not _MISSING for hook in ("__set__", "__delete__")
    )
    if is_data and callable(getter):
        return getter(found, obj, cls)
    if own.get("__set__") and callable(getter):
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
