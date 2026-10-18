from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_max_by() -> None:
    records = [starter.Record("a", 2), starter.Record("b", 5), starter.Record("c", 5)]
    assert starter.max_by(records, key=lambda item: item.score).name == "b"
    with pytest.raises(ValueError):
        starter.max_by([], key=lambda item: item)
