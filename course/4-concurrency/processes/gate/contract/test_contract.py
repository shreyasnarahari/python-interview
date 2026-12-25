from collections.abc import Callable
from statistics import median
from types import ModuleType

import pytest


class Machine:
    """Two scripted variants and a clock that only moves while one of them runs."""

    def __init__(self, *, wrong_result: bool = False) -> None:
        self.now = 0.0
        self.calls: list[str] = []
        self.wrong_result = wrong_result

    def clock(self) -> float:
        self.calls.append("clock")
        return self.now

    def variant(self, name: str) -> Callable[[int], int]:
        def run(size: int) -> int:
            first = name not in self.calls
            self.calls.append(name)
            # Each call takes a different time. The first one includes a slow start.
            self.now += size * (3 if name == "serial" else 1) + len(self.calls) + 500 * first
            return size + (self.wrong_result and name == "parallel")

        return run


def sample(subject: ModuleType, size: int, serial: list[float], parallel: list[float]) -> object:
    return subject.Sample(size, tuple(serial), tuple(parallel))


def test_measure_warms_up_and_alternates(subject: ModuleType) -> None:
    machine = Machine()
    subject.measure(
        machine.variant("serial"),
        machine.variant("parallel"),
        [10, 20],
        repeats=3,
        clock=machine.clock,
    )
    before_the_clock = machine.calls[: machine.calls.index("clock")]
    assert set(before_the_clock) == {"serial", "parallel"}, "warm up both variants first"
    timed = [name for name in machine.calls[len(before_the_clock) :] if name != "clock"]
    assert len(timed) == 12
    for first, second in zip(timed[::2], timed[1::2], strict=True):
        assert {first, second} == {"serial", "parallel"}, "alternate between the variants"


def test_measure_returns_every_raw_sample(subject: ModuleType) -> None:
    machine = Machine()
    found = subject.measure(
        machine.variant("serial"),
        machine.variant("parallel"),
        [10, 20],
        repeats=4,
        clock=machine.clock,
    )
    assert [item.size for item in found] == [10, 20]
    for item in found:
        assert len(set(item.serial)) == len(set(item.parallel)) == 4
        assert max(item.parallel) < 10 * item.size + 500, "the slow start was timed"
    # Everything the machine did after the warm-up is in the samples, and nothing else.
    warm_up = 2 * 500 + 10 * 3 + 10 + 1 + 2
    total = sum(sum(item.serial) + sum(item.parallel) for item in found)
    assert total == machine.now - warm_up


def test_measure_compares_the_results(subject: ModuleType) -> None:
    machine = Machine(wrong_result=True)
    with pytest.raises(subject.DifferentResultsError):
        subject.measure(
            machine.variant("serial"),
            machine.variant("parallel"),
            [10],
            repeats=2,
            clock=machine.clock,
        )


def test_crossover_of_clear_data(subject: ModuleType) -> None:
    samples = [
        sample(subject, 100, [4.0, 4.0, 4.0], [2.0, 2.0, 2.0]),
        sample(subject, 1, [1.0, 1.0, 1.0], [9.0, 9.0, 9.0]),
        sample(subject, 10, [3.0, 3.0, 3.0], [2.0, 2.0, 2.0]),
    ]
    assert subject.crossover(samples) == 10
    assert subject.crossover(samples[1:2]) is None
    assert subject.crossover([]) is None


def test_one_lucky_size_does_not_count(subject: ModuleType) -> None:
    samples = [
        sample(subject, 1, [2.0] * 3, [1.0] * 3),
        sample(subject, 10, [2.0] * 3, [3.0] * 3),
        sample(subject, 100, [2.0] * 3, [1.0] * 3),
    ]
    assert subject.crossover(samples) == 100
    assert subject.crossover(samples[:2]) is None


def test_one_slow_sample_does_not_decide(subject: ModuleType) -> None:
    # The means and the best times point the other way.
    assert subject.crossover([sample(subject, 5, [3.0, 3.0, 3.0], [2.0, 2.0, 99.0])]) == 5
    assert subject.crossover([sample(subject, 5, [2.0, 2.0, 99.0], [1.0, 3.0, 3.0])]) is None


def test_a_tie_is_not_a_win(subject: ModuleType) -> None:
    assert subject.crossover([sample(subject, 5, [2.0], [2.0])]) is None


def test_report_is_complete(subject: ModuleType) -> None:
    report = subject.REPORT
    assert report.python and report.platform and report.start_method
    assert report.cpus >= 1 and report.workers >= 2
    assert len({item.size for item in report.samples}) >= 5
    for item in report.samples:
        assert min(len(item.serial), len(item.parallel)) >= 5
        assert min(*item.serial, *item.parallel) > 0
    smallest = min(report.samples, key=lambda item: item.size)
    assert median(smallest.parallel) > median(smallest.serial), "measure smaller tasks as well"


def test_conclusion_follows_from_the_samples(subject: ModuleType) -> None:
    report = subject.REPORT
    assert report.samples, "the report is empty"
    assert report.crossover == subject.crossover(report.samples)
    size = report.crossover or max(item.size for item in report.samples)
    assert len(report.conclusion) >= 80
    assert str(size) in report.conclusion.replace(",", "").replace("_", "")
