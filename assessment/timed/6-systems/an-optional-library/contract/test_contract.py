import sys
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType

import pytest

Write = Callable[..., str]


@pytest.fixture
def write(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Write]:
    """Create a module with a name that nobody else uses, and return the name."""
    monkeypatch.syspath_prepend(str(tmp_path))
    before = set(sys.modules)

    def create(source: str, name: str | None = None) -> str:
        name = name or f"codec_{uuid.uuid4().hex}"
        path = tmp_path.joinpath(*name.split(".")).with_suffix(".py")
        path.parent.mkdir(exist_ok=True)
        path.write_text(source, encoding="utf-8")
        return name

    yield create
    for name in set(sys.modules) - before:
        del sys.modules[name]


@pytest.mark.keeps
def test_there_or_not(subject: ModuleType, write: Write) -> None:
    encode, way = subject.load_codec(write("def encode(text):\n    return b'fast'\n"))
    assert (encode("x"), way) == (b"fast", "fast")
    for name in ("codec_that_nobody_has", "codec_that_nobody_has.fast", "json.nothing_here"):
        assert subject.load_codec(name) == (subject.slow_encode, "slow")
    assert subject.slow_encode("größer") == "größer".encode()
    encode, way = subject.load_codec(write("def encode(text):\n    return b'1'\n", "pack_a.fast"))
    assert (encode("x"), way) == (b"1", "fast")


@pytest.mark.parametrize(
    ("source", "error", "text"),
    [
        ("import something_else_that_is_missing\n", ModuleNotFoundError, "something_else"),
        ("from json import nothing\n", ImportError, "nothing"),
        ("1 / 0\n", ZeroDivisionError, "zero"),
        ("def encode(:\n", SyntaxError, ""),
        ("encoder = 1\n", AttributeError, "encode"),
    ],
    ids=["needs another", "old version", "bug", "syntax", "no encode"],
)
def test_a_broken_library_is_no_missing_one(
    subject: ModuleType, write: Write, source: str, error: type[Exception], text: str
) -> None:
    with pytest.raises(error, match=text):
        subject.load_codec(write(source))


def test_names_that_begin_alike(subject: ModuleType, write: Write) -> None:
    name = write("")
    write(f"import {name}_core\n", name)
    with pytest.raises(ModuleNotFoundError, match=f"{name}_core"):
        subject.load_codec(name)
    short = write("", "co")
    write("import c\n", short)
    with pytest.raises(ModuleNotFoundError):
        subject.load_codec(short)
