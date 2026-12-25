"""Gate: a plugin API without types. brief.md states what a type checker must know about it."""

_MISSING = object()


def is_batch(data):
    return isinstance(data, list)


def apply(loader, data):
    """Load one piece of data, or each piece in a list."""
    if is_batch(data):
        return [loader.load(item) for item in data]
    return loader.load(data)


def first_result(loaders, data):
    """Return the result of the first loader that does not raise ValueError."""
    for loader in loaders:
        try:
            return loader.load(data)
        except ValueError:
            continue
    raise ValueError("no loader accepts this data")


class Slot:
    """A named place for a value of one type."""

    def __init__(self, name, kind):
        self.name = name
        self.kind = kind


class Host:
    def __init__(self):
        self._values = {}

    def provide(self, slot, value):
        if not isinstance(value, slot.kind):
            raise TypeError(f"{slot.name} needs {slot.kind.__name__}")
        self._values[slot.name] = value

    def get(self, slot, default=_MISSING):
        value = self._values.get(slot.name, _MISSING)
        if value is not _MISSING:
            return value
        if default is _MISSING:
            raise KeyError(slot.name)
        return default
