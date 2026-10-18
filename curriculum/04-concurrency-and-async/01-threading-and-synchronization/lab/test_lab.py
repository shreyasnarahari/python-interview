from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_locked_counter() -> None:
    counter = starter.LockedCounter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: [counter.increment() for _ in range(500)], range(8)))
    assert counter.value == 4000
