from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("streamlog_starter.py"))


def test_parse_event() -> None:
    event = starter.parse_event('{"level":"info","message":"secret"}', 4)
    assert event.level == "INFO"
    with pytest.raises(ValueError) as captured:
        starter.parse_event("not json", 7)
    assert "7" in str(captured.value)
    assert "secret" not in str(captured.value)
