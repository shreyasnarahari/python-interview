from pathlib import Path
from types import ModuleType

import pytest

from tests.static_typing import mypy_report, ways_around_typing

HEADER = """\
from collections.abc import Sequence
from typing import assert_type

from submission import Host, Loader, Slot, apply, first_result, is_batch


class ParseInt:
    def load(self, data: str, /) -> int:
        return int(data)


class Describe:
    def load(self, data: object, /) -> str:
        return str(data)


"""

LOADERS = """\
def needs_text(loader: Loader[str, object]) -> None: ...
def needs_anything(loader: Loader[object, object]) -> None: ...
def needs_int_result(loader: Loader[str, int]) -> None: ...


needs_text(ParseInt())
needs_text(Describe())
needs_anything(Describe())
needs_int_result(ParseInt())
needs_anything(ParseInt())  # rejected
needs_int_result(Describe())  # rejected
needs_text(5)  # rejected
"""

APPLY = """\
assert_type(apply(ParseInt(), "1"), int)
assert_type(apply(ParseInt(), ["1", "2"]), list[int])
apply(ParseInt(), 1)  # rejected
apply(ParseInt(), [1])  # rejected
"""

NARROWING = """\
def show(data: str | list[str]) -> None:
    if is_batch(data):
        assert_type(data, list[str])
    else:
        assert_type(data, str)
"""

SEQUENCES = """\
only_ints: list[ParseInt] = [ParseInt()]
loaders: Sequence[Loader[str, int]] = (ParseInt(), ParseInt())
assert_type(first_result(only_ints, "1"), int)
assert_type(first_result(loaders, "1"), int)
first_result(only_ints, 1)  # rejected
"""

HOST = """\
host = Host()
port = Slot("port", int)
assert_type(port, Slot[int])
host.provide(port, 80)
host.provide(port, "80")  # rejected
assert_type(host.get(port), int)
assert_type(host.get(port, None), int | None)
assert_type(host.get(port, 0), int)
assert_type(host.get(port, "none"), int | str)
host.get("port")  # rejected
"""


class ParseInt:
    def load(self, data: str, /) -> int:
        return int(data)


@pytest.mark.keeps
def test_loading_works_as_before(subject: ModuleType) -> None:
    assert subject.apply(ParseInt(), "1") == 1
    assert subject.apply(ParseInt(), ["1", "2"]) == [1, 2]
    assert subject.is_batch([]) and not subject.is_batch(("1",))

    class Upper:
        def load(self, data: str, /) -> str:
            return data.upper()

    assert subject.first_result([ParseInt(), Upper()], "a") == "A"
    assert subject.first_result((ParseInt(), Upper()), "1") == 1
    with pytest.raises(ValueError):
        subject.first_result([ParseInt()], "a")


@pytest.mark.keeps
def test_host_works_as_before(subject: ModuleType) -> None:
    host, port = subject.Host(), subject.Slot("port", int)
    assert host.get(port, None) is None
    with pytest.raises(KeyError):
        host.get(port)
    with pytest.raises(TypeError):
        host.provide(port, "80")
    host.provide(port, 0)
    assert host.get(port) == host.get(port, 5) == 0


@pytest.mark.timeout(60)
@pytest.mark.parametrize(
    "usage",
    [LOADERS, APPLY, NARROWING, SEQUENCES, HOST],
    ids=["loaders", "apply", "narrowing", "sequences", "host"],
)
def test_what_the_checker_knows(subject_path: Path, tmp_path: Path, usage: str) -> None:
    pytest.importorskip("mypy")
    assert mypy_report(subject_path, HEADER + usage, tmp_path) == []


def test_the_checker_was_not_switched_off(subject_path: Path) -> None:
    source = subject_path.read_text(encoding="utf-8")
    assert "-> " in source, "there are no annotations yet"
    assert ways_around_typing(subject_path) == set()
