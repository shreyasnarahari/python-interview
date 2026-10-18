from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_collect_cycle() -> None:
    collected, cleared = starter.collect_cycle()
    assert collected >= 1
    assert cleared is True
