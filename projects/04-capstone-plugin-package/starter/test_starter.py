import sys
from collections.abc import AsyncGenerator, Generator
from dataclasses import replace
from pathlib import Path
from types import ModuleType

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("streamforge_starter.py"))


class Append:
    def __init__(self, name: str, suffix: str) -> None:
        self.name = name
        self.suffix = suffix

    def transform(self, record: object) -> object:
        return replace(record, text=f"{record.text}{self.suffix}")


def test_sync_stream_is_lazy_and_applies_stages_in_order() -> None:
    consumed: list[int] = []

    def records() -> Generator[object, None, None]:
        for index, text in enumerate(("zero", "one")):
            consumed.append(index)
            yield starter.Record(str(index), text)

    stream = starter.Pipeline([Append("first", "-a"), Append("second", "-b")]).stream(
        records()
    )
    assert consumed == []
    assert next(stream) == starter.Result("0", "zero-a-b")
    assert consumed == [0]
    stream.close()


async def test_async_stream_has_the_same_ordering_contract() -> None:
    async def records() -> AsyncGenerator[object, None]:
        yield starter.Record("0", "zero")
        yield starter.Record("1", "one")

    stream = starter.AsyncPipeline([Append("suffix", "!")]).stream(records())
    assert [result async for result in stream] == [
        starter.Result("0", "zero!"),
        starter.Result("1", "one!"),
    ]


def test_discovery_loads_module_attributes_in_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = ModuleType("streamforge_exercise_plugins")
    module.first = Append("first", "-a")
    module.second = Append("second", "-b")
    monkeypatch.setitem(sys.modules, module.__name__, module)

    plugins = starter.discover_plugins(
        [f"{module.__name__}:second", f"{module.__name__}:first"]
    )
    assert [plugin.name for plugin in plugins] == ["second", "first"]


def test_failures_retain_context_and_original_causes() -> None:
    missing = "streamforge_missing_exercise_module:plugin"
    with pytest.raises(starter.DiscoveryError) as discovery:
        starter.discover_plugins([missing])
    assert discovery.value.spec == missing
    assert discovery.value.stage == "import"
    assert isinstance(discovery.value.__cause__, ModuleNotFoundError)

    class Broken:
        name = "broken"

        def transform(self, record: object) -> object:
            raise ValueError("original")

    with pytest.raises(starter.TransformError) as transformed:
        starter.Pipeline([Broken()]).collect([starter.Record("key", "text")])
    assert transformed.value.plugin_name == "broken"
    assert transformed.value.record_index == 0
    assert isinstance(transformed.value.__cause__, ValueError)
