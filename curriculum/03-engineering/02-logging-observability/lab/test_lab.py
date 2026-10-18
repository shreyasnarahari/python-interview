import logging
from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_summary_logging(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("lab.summary")
    with caplog.at_level(logging.INFO, logger=logger.name):
        assert starter.summarize([1, 2, 3], logger) == 6
    assert "count=3" in caplog.text
    assert "total=6" in caplog.text
    assert "[1, 2, 3]" not in caplog.text


def test_negative_value() -> None:
    with pytest.raises(ValueError):
        starter.summarize([1, -1])
