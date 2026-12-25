import multiprocessing
from collections.abc import Iterator
from multiprocessing.process import BaseProcess
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import in_thread
from tests.helpers import importable

# A forked child is a copy of its parent, so this is the one start method that already works.
METHODS = [
    pytest.param(name, marks=[pytest.mark.keeps] if name == "fork" else [])
    for name in multiprocessing.get_all_start_methods()
]


@pytest.fixture
def lab(subject: ModuleType) -> Iterator[ModuleType]:
    with importable(subject) as module:
        yield module


def convert(lab: ModuleType, *args: Any, **options: Any) -> Any:
    """Call convert_all in a daemon thread: a pool whose workers cannot start hangs forever."""
    return in_thread(lambda: lab.convert_all(*args, **options)).result(timeout=5)


@pytest.mark.parametrize("start_method", METHODS)
def test_converts_in_order(lab: ModuleType, start_method: str) -> None:
    payments = [("EUR", 1.0), ("USD", 2.0), ("EUR", 3.0), ("USD", 0.33)]
    rates = {"EUR": 2.0, "USD": 0.5}
    expected = [2.0, 1.0, 6.0, 0.17]  # rounded to cents, as before
    assert convert(lab, iter(payments), rates, start_method=start_method) == expected
    assert rates == {"EUR": 2.0, "USD": 0.5}


@pytest.mark.parametrize("start_method", METHODS)
def test_each_call_uses_its_own_rates(lab: ModuleType, start_method: str) -> None:
    for rate in (2.0, 3.0):
        assert convert(lab, [("EUR", 1.0)], {"EUR": rate}, start_method=start_method) == [rate]


@pytest.mark.parametrize("start_method", METHODS)
def test_unknown_currency_raises_key_error(lab: ModuleType, start_method: str) -> None:
    assert convert(lab, [("EUR", 1.0)], {"EUR": 1.0}, start_method=start_method) == [1.0]
    with pytest.raises(KeyError):
        convert(lab, [("USD", 1.0)], {"EUR": 1.0}, start_method=start_method)


@pytest.mark.parametrize("start_method", METHODS)
def test_workers_use_the_requested_start_method(
    monkeypatch: pytest.MonkeyPatch, lab: ModuleType, start_method: str
) -> None:
    started: list[str] = []
    real = BaseProcess.start

    def start(self: BaseProcess) -> None:
        real(self)
        started.append(type(self).__name__)

    monkeypatch.setattr(BaseProcess, "start", start)
    convert(lab, [("EUR", 1.0)], {"EUR": 1.0}, start_method=start_method)
    assert {name.lower() for name in started} == {f"{start_method}process"}
