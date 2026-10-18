from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("pipeline_starter.py"))


async def test_ingest() -> None:
    from resilient_pipeline.testing import FakeTransport

    transport = FakeTransport({1: "one", 2: "two"})
    records = await starter.ingest(transport, [2, 1])
    assert [record.record_id for record in records] == [2, 1]
    assert [record.payload for record in records] == ["two", "one"]
