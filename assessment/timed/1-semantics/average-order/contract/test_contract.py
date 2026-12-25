from types import ModuleType

import pytest

LINES = ["ada; 12.50\n", "\n", "bob; 0.99\n", "eve;3.00"]


def test_the_average(subject: ModuleType) -> None:
    assert subject.report(iter(LINES)) == subject.Report(3, 1649, 549)
    assert subject.report(LINES) == subject.Report(3, 1649, 549)


@pytest.mark.keeps
def test_nothing_sold(subject: ModuleType) -> None:
    assert subject.report([]) == subject.report(["", " \n"]) == subject.Report(0, 0, 0)


@pytest.mark.parametrize(
    "wrong",
    ["bob 0.99", "bob; free", "bob; 1.5", "bob; nan", "bob; 1e3", "bob; -1.00", "a; b; 1.00"],
)
def test_wrong_lines_are_listed(subject: ModuleType, wrong: str) -> None:
    found = subject.report(["\n", wrong, "ada; 2.00", wrong])
    assert found == subject.Report(1, 200, 200, (2, 4))
