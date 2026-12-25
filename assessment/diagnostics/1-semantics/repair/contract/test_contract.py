from types import ModuleType
from typing import Any

import pytest


@pytest.mark.keeps
def test_a_list_of_payments(subject: ModuleType) -> None:
    payments = [("ada", "5"), ("bo", "x"), ("ada", "2")]
    assert subject.totals(payments, {"bo": 1}) == ({"bo": 1, "ada": 7}, [1])


def test_a_stream_of_payments(subject: ModuleType) -> None:
    assert subject.totals(iter([("ada", "5"), ("bo", "")]), {}) == ({"ada": 5}, [1])


def test_nothing_is_shared(subject: ModuleType) -> None:
    start = {"ada": 1}
    sums, _ = subject.totals([("ada", "1")], start)
    assert (sums, start) == ({"ada": 2}, {"ada": 1})
    empty, _ = subject.totals([], start)
    empty["bo"] = 1
    assert start == {"ada": 1}


def test_calls_are_independent(subject: ModuleType) -> None:
    assert subject.totals([("ada", "1")])[0] == {"ada": 1}
    assert subject.totals([("ada", "1")])[0] == {"ada": 1}


def test_bugs_reach_the_caller(subject: ModuleType) -> None:
    amount: Any = None
    with pytest.raises(TypeError):
        subject.totals([("ada", amount)], {})
