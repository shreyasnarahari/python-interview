import sys
from types import ModuleType, SimpleNamespace

import pytest

from streamforge import DiscoveryError, Pipeline, Record, Result, discover_plugins


def test_valid_discovery_preserves_specification_order() -> None:
    plugins = discover_plugins(
        ["streamforge.builtins:uppercase", "streamforge.builtins:strip"]
    )

    assert [plugin.name for plugin in plugins] == ["uppercase", "strip"]
    assert Pipeline(plugins).collect([Record("key", " hello ")]) == [Result("key", "HELLO")]


def test_import_failure_identifies_spec_stage_and_cause() -> None:
    spec = "streamforge_missing_capstone_module:plugin"
    with pytest.raises(DiscoveryError) as captured:
        discover_plugins([spec])

    error = captured.value
    assert error.spec == spec
    assert error.stage == "import"
    assert isinstance(error.__cause__, ModuleNotFoundError)
    assert spec in str(error)
    assert "import" in str(error)


@pytest.mark.parametrize(
    "candidate",
    [
        object(),
        SimpleNamespace(name="", transform=lambda record: record),
        SimpleNamespace(name="invalid", transform=None),
    ],
)
def test_invalid_plugin_contract_is_rejected(
    candidate: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = ModuleType("capstone_invalid_plugin")
    module.plugin = candidate
    monkeypatch.setitem(sys.modules, module.__name__, module)

    with pytest.raises(DiscoveryError) as captured:
        discover_plugins([f"{module.__name__}:plugin"])
    assert captured.value.stage == "validate"
    assert captured.value.spec == f"{module.__name__}:plugin"


def test_missing_attribute_is_chained() -> None:
    spec = "streamforge.builtins:missing"
    with pytest.raises(DiscoveryError) as captured:
        discover_plugins([spec])
    assert captured.value.stage == "attribute"
    assert isinstance(captured.value.__cause__, AttributeError)
