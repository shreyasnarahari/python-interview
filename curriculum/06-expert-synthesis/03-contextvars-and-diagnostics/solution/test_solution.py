import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_nested_and_exceptional_scopes_reset_tokens() -> None:
    assert solution.current_request_id() is None
    with solution.request_context("outer"):
        assert solution.current_request_id() == "outer"
        with solution.request_context("inner"):
            assert solution.current_request_id() == "inner"
        assert solution.current_request_id() == "outer"
        with pytest.raises(LookupError):
            with solution.request_context("broken"):
                raise LookupError("injected")
        assert solution.current_request_id() == "outer"
    assert solution.current_request_id() is None

    with pytest.raises(ValueError):
        with solution.request_context(" "):
            pass
    assert solution.current_request_id() is None


async def test_await_propagation_and_task_isolation() -> None:
    async def worker(name: str) -> tuple[str | None, str | None]:
        with solution.request_context(name):
            first = await solution.request_id_after_await()
            await asyncio.sleep(0)
            return first, solution.current_request_id()

    assert solution.current_request_id() is None
    with solution.request_context("parent"):
        assert await solution.request_id_after_await() == "parent"
        assert await asyncio.gather(worker("first"), worker("second")) == [
            ("first", "first"),
            ("second", "second"),
        ]
        assert solution.current_request_id() == "parent"
    assert solution.current_request_id() is None


async def test_thread_executor_context_is_explicit() -> None:
    with solution.request_context("executor-request"):
        assert await asyncio.to_thread(solution.current_request_id) == "executor-request"
        loop = asyncio.get_running_loop()
        with ThreadPoolExecutor(max_workers=1) as pool:
            assert await loop.run_in_executor(pool, solution.current_request_id) is None
            context = copy_context()
            copied = await loop.run_in_executor(
                pool, context.run, solution.current_request_id
            )
            assert copied == "executor-request"
            assert await loop.run_in_executor(pool, solution.current_request_id) is None
    assert solution.current_request_id() is None


def test_diagnostics_redact_keys_and_known_secret_values() -> None:
    with solution.request_context("request-9"):
        result = solution.diagnostics(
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
    assert solution.current_request_id() is None
