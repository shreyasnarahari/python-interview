"""What a client of streamforge 1.2 relies on, beyond 1.1. This file never changes again."""

import asyncio
import subprocess
import sys
from collections.abc import AsyncIterator
from dataclasses import replace
from pathlib import Path
from types import ModuleType

import pytest

from streamforge import (
    Event,
    Level,
    Plugin,
    PluginError,
    TransformError,
    discover,
    load_plugin,
    transform,
    transform_async,
)

EVENTS = [Event(Level.INFO, " one "), Event(Level.ERROR, "two")]


class Shorten:
    """A plugin that is used without being installed."""

    name = "shorten"

    def transform(self, event: Event) -> Event:
        return replace(event, message=event.message[0])


def test_uses_plugins() -> None:
    plugins: list[Plugin] = [load_plugin("strip"), load_plugin("uppercase"), Shorten()]
    assert [event.message for event in transform(EVENTS, plugins)] == ["O", "T"]


def test_uses_plugins_asynchronously() -> None:
    async def source() -> AsyncIterator[Event]:
        for event in EVENTS:
            yield event

    async def client() -> list[str]:
        return [event.message async for event in transform_async(source(), [Shorten()])]

    assert asyncio.run(client()) == [" ", "t"]


def test_handles_a_failure_asynchronously() -> None:
    async def source() -> AsyncIterator[Event]:
        yield EVENTS[1]
        yield Event(Level.INFO, "")

    async def client() -> None:
        async for _ in transform_async(source(), [Shorten()]):
            pass

    with pytest.raises(TransformError) as failed:
        asyncio.run(client())
    assert (failed.value.plugin, failed.value.position) == ("shorten", 1)


def test_loads_a_plugin_from_its_module(monkeypatch: pytest.MonkeyPatch) -> None:
    module = ModuleType("modules_of_the_client")
    vars(module)["shorten"] = Shorten()
    monkeypatch.setitem(sys.modules, module.__name__, module)
    assert load_plugin("modules_of_the_client:shorten") is vars(module)["shorten"]
    with pytest.raises(PluginError) as missing:
        load_plugin("modules_of_the_client:nothing")
    assert missing.value.stage == "attribute"


def test_lists_plugins() -> None:
    found = discover()
    assert {"strip", "uppercase"} <= set(found.plugins)
    assert found.plugins["strip"].name == "strip"
    assert "strip" not in found.failures


def test_handles_failures() -> None:
    with pytest.raises(PluginError) as missing:
        load_plugin("nobody has this")
    assert (missing.value.spec, missing.value.stage) == ("nobody has this", "find")
    with pytest.raises(TransformError) as failed:
        list(transform([Event(Level.INFO, "")], [Shorten()]))
    assert (failed.value.plugin, failed.value.position) == ("shorten", 0)
    assert isinstance(failed.value.__cause__, IndexError)


def test_uses_the_option(tmp_path: Path) -> None:
    source = tmp_path / "events.jsonl"
    source.write_text('{"level": "INFO", "message": "a"}\n', encoding="utf-8")
    command = [sys.executable, "-m", "streamforge", "summary", str(source)]
    options = ["--plugin", "strip", "--plugin", "uppercase"]
    result = subprocess.run([*command, *options], capture_output=True, text=True, check=True)
    assert result.stdout.startswith("total=1\n")
    result = subprocess.run([*command[:3], "plugins"], capture_output=True, text=True, check=False)
    assert "strip: ok\n" in result.stdout and "uppercase: ok\n" in result.stdout
