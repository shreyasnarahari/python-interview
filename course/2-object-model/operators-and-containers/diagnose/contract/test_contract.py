from types import ModuleType
from unittest.mock import ANY

import pytest


@pytest.mark.keeps
def test_name_and_equality(subject: ModuleType) -> None:
    tag = subject.Tag("Python")
    assert (tag.name, repr(tag)) == ("Python", "Tag('Python')")
    assert tag == subject.Tag("python")
    assert tag != subject.Tag("ruby")
    assert tag != "Python"


@pytest.mark.keeps
def test_sorting_ignores_the_case(subject: ModuleType) -> None:
    tags = [subject.Tag(name) for name in ("b", "C", "a")]
    assert [tag.name for tag in sorted(tags)] == ["a", "b", "C"]
    assert not subject.Tag("a") < subject.Tag("A"), "equal tags are not in any order"


def test_rename_leaves_the_old_tag_alone(subject: ModuleType) -> None:
    tag = subject.Tag("old")
    tags = {tag}
    renamed = tag.rename("new")
    assert tag in tags and tag.name == "old"
    assert renamed not in tags and renamed.name == "new"


def test_a_tag_cannot_be_changed(subject: ModuleType) -> None:
    tag = subject.Tag("old")
    with pytest.raises(AttributeError):
        tag.name = "new"
    assert tag.name == "old"


def test_equal_tags_are_one_element(subject: ModuleType) -> None:
    names = ("Python", "python", "PYTHON")
    assert len({hash(subject.Tag(name)) for name in names}) == 1
    assert len({subject.Tag(name) for name in names}) == 1


def test_the_other_side_is_asked(subject: ModuleType) -> None:
    tag = subject.Tag("python")
    assert tag == ANY
    assert ANY == tag
    assert not tag != ANY


def test_order_with_other_types_is_an_error(subject: ModuleType) -> None:
    tag = subject.Tag("python")
    with pytest.raises(TypeError):
        _ = tag < 3
    with pytest.raises(TypeError):
        sorted([3, tag])
