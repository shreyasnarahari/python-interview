"""Reference for attribute-lookup/gate.

Compared with an instance, the second step has changed. The class takes the place of the instance
dictionary, but it is searched along its MRO, and what is found there is bound with the instance
None. That is how User.method gives the plain function and User.field can give the descriptor.

A method of the metaclass is an attribute of the class, not of its instances: the lookup for an
instance never looks at the metaclass.
"""

_MISSING = object()


def _in_mro(cls: type, name: str) -> object:
    for base in cls.__mro__:
        if name in base.__dict__:
            return base.__dict__[name]
    return _MISSING


def _hook(attribute: object, name: str) -> object:
    return _MISSING if attribute is _MISSING else _in_mro(type(attribute), name)


def class_lookup(cls: type, name: str) -> object:
    meta = type(cls)
    on_meta = _in_mro(meta, name)
    meta_getter = _hook(on_meta, "__get__")
    is_data = any(_hook(on_meta, hook) is not _MISSING for hook in ("__set__", "__delete__"))
    if is_data and callable(meta_getter):
        return meta_getter(on_meta, cls, meta)

    on_class = _in_mro(cls, name)
    if on_class is not _MISSING:
        getter = _hook(on_class, "__get__")
        return getter(on_class, None, cls) if callable(getter) else on_class

    if callable(meta_getter):
        return meta_getter(on_meta, cls, meta)
    if on_meta is not _MISSING:
        return on_meta
    fallback = _in_mro(meta, "__getattr__")
    if callable(fallback):
        return fallback(cls, name)
    raise AttributeError(name)
