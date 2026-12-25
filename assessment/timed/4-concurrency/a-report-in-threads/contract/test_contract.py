import threading
from collections import Counter
from collections.abc import Iterator
from types import ModuleType

import pytest

from tests.concurrency import in_thread


@pytest.mark.keeps
def test_sums(subject: ModuleType) -> None:
    calls: Counter[str] = Counter()

    def read(name: str) -> dict[str, int]:
        calls[name] += 1
        return {"all": 1, name: 5}

    before = threading.active_count()
    assert subject.totals(["a", "b"], read) == {"all": 2, "a": 5, "b": 5}
    assert calls == {"a": 1, "b": 1}
    assert subject.totals([], read) == {}
    assert threading.active_count() == before


def test_errors_are_shown(subject: ModuleType) -> None:
    done = []

    def read(name: str) -> dict[str, int]:
        if name in ("b", "d"):
            raise OSError("damaged")
        done.append(name)
        return {"all": 1}

    with pytest.raises(ExceptionGroup) as caught:
        subject.totals(["a", "b", "c", "d", "e"], read, workers=2)
    errors = caught.value.exceptions
    assert [type(error) for error in errors] == [OSError, OSError]
    assert [["b" in str(e.__notes__), "d" in str(e.__notes__)[-6:]] for e in errors] == [
        [True, False],
        ["b" in str(errors[1].__notes__), True],
    ]
    assert sorted(done) == ["a", "c", "e"]


class Meeting(dict[str, int]):
    """Two files hand out their numbers at the same moment, step by step."""

    barrier = threading.Barrier(2)

    def items(self) -> Iterator[tuple[str, int]]:  # type: ignore[override]
        for item in super().items():
            try:
                self.barrier.wait(timeout=0.3)
            except threading.BrokenBarrierError:
                pass
            yield item


class SlowKey(str):
    """A key that lets other threads run whenever somebody looks it up."""

    def __hash__(self) -> int:
        threading.Event().wait(0.0005)
        return super().__hash__()

    def __eq__(self, other: object) -> bool:
        return super().__eq__(other)


def test_no_number_is_lost(subject: ModuleType) -> None:
    def read(name: str) -> dict[str, int]:
        return Meeting({SlowKey("all"): 1})

    for _ in range(5):
        Meeting.barrier = threading.Barrier(2)
        future = in_thread(subject.totals, ["a", "b"], read, 2)
        assert future.result(timeout=10) == {"all": 2}
