import warnings


def modern(user_id: int, name: str) -> tuple[int, str]:
    if type(user_id) is not int or user_id <= 0:
        raise ValueError("user_id must be a positive integer")
    return user_id, name.strip()


def legacy(record: str) -> tuple[int, str]:
    warnings.warn("use modern()", DeprecationWarning, stacklevel=2)
    user_id, separator, name = record.partition(":")
    if not separator:
        raise ValueError("invalid legacy record")
    return modern(int(user_id), name)


def main() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert legacy("7: Ada ") == modern(7, "Ada")
    assert len(caught) == 1
    assert caught[0].category is DeprecationWarning
    assert modern(7, " Ada ") == (7, "Ada")
