import asyncio
from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


async def test_failure_cancels_sibling() -> None:
    cancelled = asyncio.Event()

    async def slow() -> int:
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            cancelled.set()
            raise
        return 0

    async def fail() -> int:
        await asyncio.sleep(0)
        raise ValueError("injected")

    with pytest.raises(ExceptionGroup):
        await starter.run_all([slow(), fail()])
    assert cancelled.is_set()
