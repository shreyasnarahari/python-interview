import sys
from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_runtime_info() -> None:
    info = solution.runtime_info()
    assert isinstance(info["version"], str)
    assert isinstance(info["gil_enabled"], bool)
    assert isinstance(info["free_threaded_config"], bool)
    if hasattr(sys, "_is_gil_enabled"):
        assert info["gil_enabled"] == sys._is_gil_enabled()
