from pathlib import Path
from types import ModuleType
from typing import Any

import pytest


class RecordingPath:
    """A path that keeps every file it has opened, so that nothing closes them by chance."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.files: list[Any] = []
        self.lines_read = 0

    def open(self, *args: Any, **kwargs: Any) -> Any:
        file = self.path.open(*args, **kwargs)
        self.files.append(file)
        return file

    @property
    def still_open(self) -> int:
        return sum(not file.closed for file in self.files)


@pytest.fixture
def path(tmp_path: Path) -> RecordingPath:
    file = tmp_path / "log.txt"
    file.write_text("a\nb\nc\n\ne", encoding="utf-8")
    return RecordingPath(file)


@pytest.mark.keeps
def test_one_batch_after_the_other(subject: ModuleType, path: RecordingPath) -> None:
    found = [list(batch) for batch in subject.read_batches(path, 2)]
    assert found == [["a", "b"], ["c", ""], ["e"]]


def test_batches_can_be_kept(subject: ModuleType, path: RecordingPath) -> None:
    assert list(subject.read_batches(path, 2)) == [["a", "b"], ["c", ""], ["e"]]


def test_the_file_is_closed_at_the_end(subject: ModuleType, path: RecordingPath) -> None:
    batches = subject.read_batches(path, 2)
    assert path.files == [], "the file was opened too early"
    next(batches)
    assert path.still_open == 1
    list(batches)
    assert path.still_open == 0


def test_the_file_is_closed_with_the_generator(subject: ModuleType, path: RecordingPath) -> None:
    batches = subject.read_batches(path, 2)
    next(batches)
    batches.close()
    assert path.still_open == 0


def test_the_file_is_closed_after_an_error(subject: ModuleType, tmp_path: Path) -> None:
    file = tmp_path / "broken.txt"
    file.write_bytes(b"a\nb\n" + b"x" * 20_000 + b"\n\xff\n")
    path = RecordingPath(file)
    batches = subject.read_batches(path, 1)
    with pytest.raises(UnicodeDecodeError):
        list(batches)
    assert path.still_open == 0


def test_first_batch(
    subject: ModuleType, path: RecordingPath, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CPython closes a generator as soon as nobody refers to it. Other references, for example
    # in a traceback, prevent that. So this test keeps one.
    kept: list[Any] = []
    real = subject.read_batches

    def remember(*args: Any) -> Any:
        kept.append(real(*args))
        return kept[-1]

    monkeypatch.setattr(subject, "read_batches", remember)
    assert subject.first_batch(path, 2) == ["a", "b"]
    assert path.still_open == 0, "the generator is only paused, and so is its cleanup"
    (tmp_path / "empty.txt").touch()
    empty = RecordingPath(tmp_path / "empty.txt")
    assert subject.first_batch(empty, 2) == []
    assert empty.still_open == 0


@pytest.mark.parametrize("size", [0, -1])
def test_wrong_size(subject: ModuleType, path: RecordingPath, size: int) -> None:
    with pytest.raises(ValueError):
        next(iter(subject.read_batches(path, size)))
    assert path.still_open == 0


def test_no_more_than_needed_is_read(subject: ModuleType, tmp_path: Path) -> None:
    file = tmp_path / "large.txt"
    file.write_text("line\n" * 200_000, encoding="utf-8")
    path = RecordingPath(file)
    batches = subject.read_batches(path, 10)
    first, second = next(batches), next(batches)
    assert first == second == ["line"] * 10 and first is not second
    assert path.files[0].buffer.tell() < 100_000
    batches.close()
