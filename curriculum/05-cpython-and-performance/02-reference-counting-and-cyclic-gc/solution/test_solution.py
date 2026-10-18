from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_collect_cycle() -> None:
    collected, cleared = solution.collect_cycle()
    assert collected >= 1
    assert cleared is True
