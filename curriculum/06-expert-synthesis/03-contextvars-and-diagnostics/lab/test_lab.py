import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_nested_and_exceptional_scopes_reset_tokens() -> None:
    assert starter.current_request_id() is None
    with starter.request_context("outer"):
        assert starter.current_request_id() == "outer"
        with starter.request_context("inner"):
            assert starter.current_request_id() == "inner"
        assert starter.current_request_id() == "outer"
        with pytest.raises(LookupError):
            with starter.request_context("broken"):
                raise LookupError("injected")
        assert starter.current_request_id() == "outer"
    assert starter.current_request_id() is None

    with pytest.raises(ValueError):
        with starter.request_context(" "):
            pass
    assert starter.current_request_id() is None


async def test_await_propagation_and_task_isolation() -> None:
    async def worker(name: str) -> tuple[str | None, str | None]:
        with starter.request_context(name):
            first = await starter.request_id_after_await()
            await asyncio.sleep(0)
            return first, starter.current_request_id()

    assert starter.current_request_id() is None
    with starter.request_context("parent"):
        assert await starter.request_id_after_await() == "parent"
        assert await asyncio.gather(worker("first"), worker("second")) == [
            ("first", "first"),
            ("second", "second"),
        ]
        assert starter.current_request_id() == "parent"
    assert starter.current_request_id() is None


async def test_thread_executor_context_is_explicit() -> None:
    with starter.request_context("executor-request"):
        assert await asyncio.to_thread(starter.current_request_id) == "executor-request"
        loop = asyncio.get_running_loop()
        with ThreadPoolExecutor(max_workers=1) as pool:
            assert await loop.run_in_executor(pool, starter.current_request_id) is None
            context = copy_context()
            copied = await loop.run_in_executor(
                pool, context.run, starter.current_request_id
            )
            assert copied == "executor-request"
            assert await loop.run_in_executor(pool, starter.current_request_id) is None
    assert starter.current_request_id() is None


def test_diagnostics_redact_keys_and_known_secret_values() -> None:
    with starter.request_context("request-9"):
        result = starter.diagnostics(
            "request failed for s3cr3t",
            fields={"api_key": "s3cr3t", "user": "ada"},
            error=ValueError("rejected s3cr3t"),
        )
    assert result["request_id"] == "request-9"
    assert result["message"] == "request failed for [redacted]"
    assert result["field.api_key"] == "[redacted]"
    assert result["field.user"] == "ada"
    assert result["error_type"] == "ValueError"
    assert "s3cr3t" not in repr(result)
    assert starter.current_request_id() is None
