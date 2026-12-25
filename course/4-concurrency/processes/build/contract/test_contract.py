import inspect
import multiprocessing
import os
import pickle
from array import array
from collections.abc import Iterator
from concurrent.futures import Future, ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import shared_memory
from operator import add
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import in_thread
from tests.helpers import importable

# The chunks are Python expressions, and eval is the function: every start method can send both.
METHODS = multiprocessing.get_all_start_methods()


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


class Pools:
    """What the submission asked of ProcessPoolExecutor."""

    def __init__(self) -> None:
        self.start_methods: list[str] = []
        self.task_sizes: list[int] = []


@pytest.fixture
def pools(monkeypatch: pytest.MonkeyPatch) -> Pools:
    seen = Pools()
    real_init, real_submit = ProcessPoolExecutor.__init__, ProcessPoolExecutor.submit

    def init(self: ProcessPoolExecutor, *args: Any, **kwargs: Any) -> None:
        bound = inspect.signature(real_init).bind(self, *args, **kwargs)
        context = bound.arguments.get("mp_context") or multiprocessing.get_context()
        seen.start_methods.append(context.get_start_method())
        real_init(self, *args, **kwargs)

    def submit(self: ProcessPoolExecutor, *args: Any, **kwargs: Any) -> Future[Any]:
        seen.task_sizes.append(len(pickle.dumps((args, kwargs))))
        return real_submit(self, *args, **kwargs)

    monkeypatch.setattr(ProcessPoolExecutor, "__init__", init)
    monkeypatch.setattr(ProcessPoolExecutor, "submit", submit)
    return seen


@pytest.fixture
def blocks(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The names of all shared memory blocks that this process creates."""
    names: list[str] = []
    real = shared_memory.SharedMemory

    class Recorded(real):  # type: ignore[valid-type, misc]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            names.append(self.name)

    monkeypatch.setattr(shared_memory, "SharedMemory", Recorded)
    return names


# "pools" and "blocks" come before "subject", so that they are active when it is imported.
@pytest.fixture
def lab(pools: Pools, blocks: list[str], subject: ModuleType) -> Iterator[ModuleType]:
    with importable(subject) as module:
        yield module


def is_gone(name: str) -> bool:
    try:
        shared_memory.SharedMemory(name=name).close()
    except FileNotFoundError:
        return True
    return False


@pytest.mark.parametrize("start_method", METHODS)
def test_combines_in_order_with_every_start_method(
    lab: ModuleType, pools: Pools, start_method: str
) -> None:
    # The first chunk is the slowest one.
    chunks = ["__import__('time').sleep(0.1) or 'a'", "'b'", "'c'"]
    assert lab.parallel_reduce(chunks, eval, add, start_method=start_method) == "abc"
    assert pools.start_methods == [start_method]


def test_uses_the_default_start_method_and_other_processes(lab: ModuleType, pools: Pools) -> None:
    chunks = iter(["{__import__('os').getpid()}"] * 3)
    pids = lab.parallel_reduce(chunks, eval, set.union)
    assert pids and os.getpid() not in pids
    assert pools.start_methods == [multiprocessing.get_start_method()]


def test_names_the_failed_chunk(lab: ModuleType) -> None:
    with pytest.raises(lab.ChunkError) as caught:
        lab.parallel_reduce(["1", "1 // 0", "2", "[][0]"], eval, add)
    assert caught.value.index == 1
    assert isinstance(caught.value.__cause__, ZeroDivisionError)


def test_a_failure_stops_the_chunks_that_wait(lab: ModuleType, tmp_path: Path) -> None:
    slow = "__import__('time').sleep(0.02)"
    chunks = ["1 // 0"]
    chunks += [f"open({str(tmp_path / str(n))!r}, 'w').close() or {slow} or 0" for n in range(60)]
    with pytest.raises(lab.ChunkError):
        lab.parallel_reduce(chunks, eval, add, workers=1)
    assert len(list(tmp_path.iterdir())) < 30


def test_a_dead_worker_is_reported(lab: ModuleType) -> None:
    call = in_thread(lambda: lab.parallel_reduce(["__import__('os')._exit(3)", "1"], eval, add))
    assert isinstance(call.exception(timeout=8), BrokenProcessPool)


def test_invalid_arguments(lab: ModuleType) -> None:
    with pytest.raises(ValueError):
        lab.parallel_reduce([], eval, add)
    with pytest.raises(ValueError):
        lab.parallel_reduce(["1"], eval, add, workers=0)
    with pytest.raises(ValueError):
        lab.parallel_sum(array("q", [1]), workers=0)


@pytest.mark.parametrize("start_method", METHODS)
def test_sum_sends_no_numbers_and_leaves_no_block(
    lab: ModuleType, pools: Pools, blocks: list[str], start_method: str
) -> None:
    numbers = array("q", range(10_000))
    total = lab.parallel_sum(numbers, workers=3, start_method=start_method)
    assert total == sum(numbers)
    assert 1 <= len(pools.task_sizes) <= 12
    assert max(pools.task_sizes) < 1000
    assert blocks, "the numbers were not in shared memory"
    assert all(map(is_gone, blocks))


def test_sum_of_few_numbers(lab: ModuleType) -> None:
    assert lab.parallel_sum(array("q", [5, -2]), workers=3) == 3
    assert lab.parallel_sum(array("q")) == 0


def test_a_failing_sum_leaves_no_block(
    lab: ModuleType, blocks: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(self: ProcessPoolExecutor, *args: Any, **kwargs: Any) -> Future[Any]:
        raise InjectedError

    monkeypatch.setattr(ProcessPoolExecutor, "submit", refuse)
    with pytest.raises(InjectedError):
        lab.parallel_sum(array("q", [1, 2, 3]))
    assert blocks and all(map(is_gone, blocks))
