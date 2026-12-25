from types import ModuleType
from unittest.mock import ANY

import pytest


def test_versions_are_separate(subject: ModuleType) -> None:
    first, second = subject.Version("1.10"), subject.Version("2.0.1")
    assert (first.parts, second.parts) == ((1, 10), (2, 0, 1))
    assert (first.major, second.major) == (1, 2)


def test_versions_as_keys(subject: ModuleType) -> None:
    versions = [subject.Version(text) for text in ("1.0", "1.1", "1.0")]
    assert len(set(versions)) == 2
    assert versions[0] == versions[2] != versions[1]


def test_order(subject: ModuleType) -> None:
    texts = ["1.10", "1.9", "1.9.1"]
    found = sorted(subject.Version(text) for text in texts)
    assert [version.parts for version in found] == [(1, 9), (1, 9, 1), (1, 10)]
    assert not subject.Version("1.9") < subject.Version("1.9")


def test_other_types(subject: ModuleType) -> None:
    version = subject.Version("1.0")
    assert version != "1.0" and version != (1, 0)
    assert version == ANY
    with pytest.raises(TypeError):
        sorted([version, "1.0"])
    with pytest.raises(TypeError):
        sorted(["1.0", version])


@pytest.mark.parametrize("name", ["parts", "major"])
def test_versions_cannot_be_changed(subject: ModuleType, name: str) -> None:
    version = subject.Version("1.0")
    with pytest.raises(AttributeError):
        setattr(version, name, 5)
