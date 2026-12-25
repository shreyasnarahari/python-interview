import os
import stat
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

NEW_TEXT = "new content\n"


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


class Stop(BaseException):
    """Like KeyboardInterrupt, but an escaped one does not end the whole test run."""


def mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


@pytest.fixture
def synced(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[tuple[int, str]]:
    """Record (synced file size, content of the target at that moment) per os.fsync."""
    calls: list[tuple[int, str]] = []
    real = os.fsync

    def record(descriptor: int) -> None:
        real(descriptor)
        details = os.fstat(descriptor)
        if stat.S_ISREG(details.st_mode):
            calls.append((details.st_size, (tmp_path / "result.txt").read_text(encoding="utf-8")))

    monkeypatch.setattr(os, "fsync", record)
    return calls


def test_readers_see_the_old_content_until_the_block_ends(
    subject: ModuleType, tmp_path: Path
) -> None:
    target = tmp_path / "result.txt"
    target.write_text("old", encoding="utf-8")
    with subject.atomic_writer(target) as stream:
        stream.write(NEW_TEXT)
        stream.flush()
        assert target.read_text(encoding="utf-8") == "old"
    assert target.read_text(encoding="utf-8") == NEW_TEXT
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.skipif(os.name != "posix", reason="needs POSIX permission bits")
def test_permissions_are_kept(subject: ModuleType, tmp_path: Path) -> None:
    target, ordinary = tmp_path / "result.txt", tmp_path / "ordinary.txt"
    ordinary.touch()
    with subject.atomic_writer(target) as stream:
        stream.write(NEW_TEXT)
    assert mode(target) == mode(ordinary)
    target.chmod(0o640)
    with subject.atomic_writer(target) as stream:
        stream.write(NEW_TEXT)
    assert mode(target) == 0o640


# "synced" comes before "subject", so os.fsync is replaced before the module is imported.
def test_content_is_on_disk_before_it_replaces_the_target(
    synced: list[tuple[int, str]], subject: ModuleType, tmp_path: Path
) -> None:
    target = tmp_path / "result.txt"
    target.write_text("old", encoding="utf-8")
    with subject.atomic_writer(target) as stream:
        stream.write(NEW_TEXT)
    assert (len(NEW_TEXT), "old") in synced


def test_failure_keeps_the_target_and_cleans_up(subject: ModuleType, tmp_path: Path) -> None:
    target = tmp_path / "result.txt"
    target.write_text("old", encoding="utf-8")
    with pytest.raises(InjectedError):
        with subject.atomic_writer(target) as stream:
            stream.write("partial")
            raise InjectedError
    assert target.read_text(encoding="utf-8") == "old"
    assert list(tmp_path.iterdir()) == [target]


def test_every_kind_of_error_cleans_up(subject: ModuleType, tmp_path: Path) -> None:
    target = tmp_path / "result.txt"
    with pytest.raises(Stop):
        with subject.atomic_writer(target) as stream:
            stream.write("partial")
            raise Stop
    assert list(tmp_path.iterdir()) == []


def test_two_writers_at_the_same_time(subject: ModuleType, tmp_path: Path) -> None:
    target = tmp_path / "result.txt"
    with subject.atomic_writer(target) as outer:
        outer.write("outer")
        with subject.atomic_writer(target) as inner:
            inner.write("inner")
        assert target.read_text(encoding="utf-8") == "inner"
    assert target.read_text(encoding="utf-8") == "outer"
    assert list(tmp_path.iterdir()) == [target]


# ----------------------------------------------------------------- translate


class ConfigError(Exception):
    pass


class StorageError(Exception):
    pass


def raised(subject: ModuleType, errors: Any, error: BaseException) -> BaseException:
    with pytest.raises(BaseException) as caught:
        with subject.translate(errors):
            raise error
    return caught.value


def test_translate_keeps_the_text_and_the_cause(subject: ModuleType) -> None:
    error = PermissionError("no access")
    found = raised(subject, {KeyError: ConfigError, OSError: StorageError}, error)
    assert type(found) is StorageError and str(found) == "no access"
    assert found.__cause__ is error
    with subject.translate({OSError: StorageError}):
        pass


def test_translate_takes_the_closest_type(subject: ModuleType) -> None:
    errors = {Exception: ConfigError, OSError: StorageError, LookupError: ConfigError}
    assert type(raised(subject, errors, FileNotFoundError("x"))) is StorageError
    errors = {FileNotFoundError: ConfigError, OSError: StorageError}
    assert type(raised(subject, errors, FileNotFoundError("x"))) is ConfigError
    assert type(raised(subject, errors, PermissionError("x"))) is StorageError


def test_translate_leaves_other_errors_alone(subject: ModuleType) -> None:
    for error in (ValueError("x"), Stop(), InjectedError()):
        found = raised(subject, {OSError: StorageError}, error)
        assert found is error and found.__cause__ is None


def test_translate_does_not_translate_twice(subject: ModuleType) -> None:
    error = StorageError("already clear")
    assert raised(subject, {Exception: StorageError}, error) is error
    assert error.__cause__ is None
