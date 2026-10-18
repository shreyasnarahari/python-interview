def copy_with_append(values: list[int], value: int) -> list[int]:
    """Return a new list while leaving ownership of the input with the caller."""
    return [*values, value]
