import sys
from collections.abc import Iterator
from types import ModuleType

import pytest

from streamforge import (
    Event,
    Level,
    PluginError,
    TransformError,
    discover,
    load_plugin,
    transform,
)

EVENT = Event(Level.INFO, " hello ")


def test_own_plugins_are_declared() -> None:
    assert {"strip", "uppercase"} <= discover().plugins.keys()
    plugins = [load_plugin("uppercase"), load_plugin("strip")]
    assert list(transform([EVENT], plugins)) == [Event(Level.INFO, "HELLO")]


@pytest.mark.parametrize(
    ("spec", "stage"),
    [
        (":x", "parse"),
        ("nobody", "find"),
        ("nothing_here:x", "import"),
        ("json:nothing", "attribute"),
        ("json:dumps", "validate"),
    ],
)
def test_stages(spec: str, stage: str) -> None:
    with pytest.raises(PluginError) as caught:
        load_plugin(spec)
    assert (caught.value.spec, caught.value.stage) == (spec, stage)


def test_a_failing_plugin(monkeypatch: pytest.MonkeyPatch) -> None:
    class Failing:
        name = "failing"

        def transform(self, event: Event) -> Event:
            raise KeyError(event.message)

    module = ModuleType("failing_plugin")
    vars(module)["plugin"] = Failing()
    monkeypatch.setitem(sys.modules, "failing_plugin", module)
    closed = []

    def source() -> Iterator[Event]:
        try:
            yield EVENT
        finally:
            closed.append(True)

    events = source()
    with pytest.raises(TransformError, match="'failing' failed for event 0") as caught:
        list(transform(events, [load_plugin("failing_plugin:plugin")]))
    assert isinstance(caught.value.__cause__, KeyError)
    assert closed == [True]
