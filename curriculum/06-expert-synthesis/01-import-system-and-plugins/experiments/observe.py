import importlib


def main() -> None:
    loaded: list[str] = []
    failures: dict[str, str] = {}
    for name in sorted(("math", "_curriculum_missing_plugin", "json")):
        try:
            module = importlib.import_module(name)
        except ImportError as error:
            failures[name] = type(error).__name__
        else:
            loaded.append(module.__name__)
    assert loaded == ["json", "math"]
    assert failures == {"_curriculum_missing_plugin": "ModuleNotFoundError"}
