from types import ModuleType

import pytest

SAME = [("Report.txt", "report.TXT"), ("STRASSE", "straße"), ("a", "a")]


@pytest.mark.keeps
def test_text_stays_as_written(subject: ModuleType) -> None:
    name = subject.FileName("Report.txt")
    assert (str(name), name.text, repr(name)) == ("Report.txt",) * 2 + ("FileName('Report.txt')",)


@pytest.mark.parametrize(("one", "two"), SAME)
def test_the_same_file(subject: ModuleType, one: str, two: str) -> None:
    first, second = subject.FileName(one), subject.FileName(two)
    assert first == second and hash(first) == hash(second)
    assert len({first, second}) == 1 and {first: 1}[second] == 1
    assert first != subject.FileName(one + "x")
    assert first != one and one != first
    assert not first < second and first <= second and first >= second


def test_sorting(subject: ModuleType) -> None:
    names = [subject.FileName(text) for text in ("b", "C", "a", "B2")]
    assert [str(name) for name in sorted(names)] == ["a", "b", "B2", "C"]
    assert max(names).text == "C" and names[0] > names[2]


@pytest.mark.parametrize("other", [None, "a", 5], ids=repr)
def test_other_types(subject: ModuleType, other: object) -> None:
    name = subject.FileName("b")
    assert name != other
    for compare in (lambda: name < other, lambda: name >= other, lambda: sorted([name, other])):
        with pytest.raises(TypeError):
            compare()


def test_it_does_not_change(subject: ModuleType) -> None:
    name = subject.FileName("a")
    with pytest.raises(AttributeError):
        name.text = "b"
